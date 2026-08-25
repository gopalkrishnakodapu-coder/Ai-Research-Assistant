import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User, Paper, LiteratureReview
from schemas import LiteratureReviewRequest, LiteratureReviewResponse
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete
router = APIRouter(prefix="/literature", tags=["literature"])
SYSTEM = """You are a research-review writer. Synthesize only the supplied paper excerpts. Clearly distinguish findings and identify agreements, contradictions, methods, limitations, and open directions. Do not invent facts or citations."""
@router.post("/review", response_model=LiteratureReviewResponse)
def review(payload: LiteratureReviewRequest, db: Session=Depends(get_db), current_user: User=Depends(get_current_user)):
    if not payload.paper_ids: raise HTTPException(400, "Select at least one paper")
    papers=db.query(Paper).filter(Paper.id.in_(payload.paper_ids), Paper.owner_id==current_user.id).all()
    if len(papers)!=len(set(payload.paper_ids)): raise HTTPException(404,"One or more papers not found")
    contexts=[]
    for p in papers:
        chunks=query_paper(p.id,"main contribution methodology results limitations future work",top_k=6)
        contexts.append(f"PAPER: {p.title}\n"+"\n".join(c["text"] for c in chunks))
    prompt=f"Research question: {payload.research_question or 'Synthesize the literature'}\n\n"+"\n\n".join(contexts)
    content=complete(SYSTEM,prompt,max_tokens=1800)
    row=LiteratureReview(user_id=current_user.id,title=payload.title,paper_ids=[p.id for p in papers],content=content)
    db.add(row); db.commit(); db.refresh(row)
    return LiteratureReviewResponse(id=row.id,title=row.title,paper_ids=row.paper_ids,content=row.content)
@router.get("/history")
def history(db:Session=Depends(get_db), current_user:User=Depends(get_current_user)):
    return db.query(LiteratureReview).filter(LiteratureReview.user_id==current_user.id).order_by(LiteratureReview.created_at.desc()).all()
