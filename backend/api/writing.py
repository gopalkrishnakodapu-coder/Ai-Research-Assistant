from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,Paper
from schemas import WritingRequest,WritingResponse
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete
router=APIRouter(prefix="/writing",tags=["writing"])
SYSTEM="You are an academic writing assistant. Use only supplied research context for factual claims. Do not fabricate results or citations. Produce clear, original academic prose and mark placeholders when information is missing."
@router.post("",response_model=WritingResponse)
def writing(payload:WritingRequest,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    if not payload.task.strip(): raise HTTPException(400,"Task is required")
    papers=db.query(Paper).filter(Paper.id.in_(payload.paper_ids),Paper.owner_id==current_user.id).all() if payload.paper_ids else []
    if payload.paper_ids and len(papers)!=len(set(payload.paper_ids)): raise HTTPException(404,"One or more papers not found")
    contexts=[]
    for p in papers:
        chunks=query_paper(p.id,"main contribution method results limitations",top_k=6)
        contexts.append(f"{p.title}\n"+"\n".join(c["text"] for c in chunks))
    content=complete(SYSTEM,f"Task: {payload.task}\nInstructions: {payload.instructions or 'Use a professional academic style.'}\nContext:\n{chr(10).join(contexts)}",max_tokens=1800)
    return WritingResponse(content=content)
