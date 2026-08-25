from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import User
from auth.auth import get_current_user
from rag.embeddings import query_global

router = APIRouter(prefix="/search", tags=["search"])


@router.get("")
def semantic_search(q: str, top_k: int = 8, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Semantic search across all of the user's papers using vector similarity
    (as opposed to keyword search)."""
    results = query_global(q, top_k=top_k, owner_id=current_user.id)
    return {"query": q, "results": results}
