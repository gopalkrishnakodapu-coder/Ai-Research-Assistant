import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, Paper
from schemas import CompareRequest, CompareResponse
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete, COMPARE_SYSTEM

router = APIRouter(prefix="/compare", tags=["compare"])


@router.post("", response_model=CompareResponse)
def compare(payload: CompareRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper_a = db.query(Paper).filter(Paper.id == payload.paper_id_a, Paper.owner_id == current_user.id).first()
    paper_b = db.query(Paper).filter(Paper.id == payload.paper_id_b, Paper.owner_id == current_user.id).first()
    if not paper_a or not paper_b:
        raise HTTPException(status_code=404, detail="One or both papers not found")

    ctx_a = "\n\n".join(c["text"] for c in query_paper(paper_a.id, "dataset method algorithm accuracy limitations future work", top_k=8))
    ctx_b = "\n\n".join(c["text"] for c in query_paper(paper_b.id, "dataset method algorithm accuracy limitations future work", top_k=8))

    user_prompt = (
        f"Paper A: {paper_a.title}\n{ctx_a}\n\n"
        f"Paper B: {paper_b.title}\n{ctx_b}"
    )
    raw = complete(COMPARE_SYSTEM, user_prompt, max_tokens=1200)

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        # Model didn't return clean JSON -- fall back to a narrative-only response
        parsed = {"table": {}, "narrative": raw}

    return CompareResponse(table=parsed.get("table", {}), narrative=parsed.get("narrative", ""))
