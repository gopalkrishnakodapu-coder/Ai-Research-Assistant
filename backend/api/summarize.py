from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, Paper, Summary
from schemas import SummarizeRequest, SummarizeResponse
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete, SUMMARY_SYSTEM_BY_MODE

router = APIRouter(prefix="/summarize", tags=["summarize"])


@router.post("", response_model=SummarizeResponse)
def summarize(payload: SummarizeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == payload.paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    if paper.status != "ready":
        raise HTTPException(status_code=409, detail=f"Paper is still {paper.status}")

    system = SUMMARY_SYSTEM_BY_MODE.get(payload.mode)
    if not system:
        raise HTTPException(status_code=400, detail=f"Unknown mode '{payload.mode}'")

    # Pull broad context: query with generic prompts covering standard sections
    chunks = query_paper(paper.id, "abstract methodology results conclusion contributions", top_k=10)
    context = "\n\n".join(c["text"] for c in chunks)

    content = complete(system, f"Paper title: {paper.title}\n\nContent:\n{context}", max_tokens=900)

    record = Summary(paper_id=paper.id, mode=payload.mode, content=content)
    db.add(record)
    db.commit()

    return SummarizeResponse(mode=payload.mode, content=content)


@router.get("/{paper_id}/history")
def summary_history(paper_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return db.query(Summary).filter(Summary.paper_id == paper_id).order_by(Summary.created_at.desc()).all()
