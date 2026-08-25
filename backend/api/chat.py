from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, Paper, ChatMessage
from schemas import ChatRequest, ChatResponse, SourceRef
from auth.auth import get_current_user
from rag.embeddings import query_paper, query_global
from rag.llm_service import complete, RAG_CHAT_SYSTEM

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if payload.paper_id:
        paper = db.query(Paper).filter(Paper.id == payload.paper_id, Paper.owner_id == current_user.id).first()
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found")
        if paper.status != "ready":
            raise HTTPException(status_code=409, detail=f"Paper is still {paper.status}")
        results = query_paper(payload.paper_id, payload.message, top_k=6)
    else:
        results = query_global(payload.message, top_k=6, owner_id=current_user.id)

    if not results:
        answer = "I couldn't find relevant content in your papers to answer that. Try uploading a paper first or rephrasing your question."
        sources = []
        confidence = 0.0
    else:
        context = "\n\n".join(
            f"[Source {i+1} | {r['paper_title']} | p. {r['page']}]\n{r['text']}"
            for i, r in enumerate(results)
        )
        user_prompt = f"Question: {payload.message}\n\nExcerpts:\n{context}"
        answer = complete(RAG_CHAT_SYSTEM, user_prompt, max_tokens=800)
        sources = [
            SourceRef(
                paper_id=r["paper_id"],
                paper_title=r["paper_title"],
                page=r["page"],
                snippet=r["text"][:280],
                score=round(r["score"], 3),
            )
            for r in results
        ]
        confidence = round(sum(r["score"] for r in results) / len(results), 3)

    db.add(ChatMessage(user_id=current_user.id, paper_id=payload.paper_id, role="user", content=payload.message))
    db.add(ChatMessage(
        user_id=current_user.id,
        paper_id=payload.paper_id,
        role="assistant",
        content=answer,
        sources=[s.model_dump() for s in sources],
    ))
    db.commit()

    return ChatResponse(answer=answer, sources=sources, confidence=confidence)


@router.get("/history")
def chat_history(paper_id: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id)
    if paper_id:
        q = q.filter(ChatMessage.paper_id == paper_id)
    return q.order_by(ChatMessage.created_at.asc()).all()
