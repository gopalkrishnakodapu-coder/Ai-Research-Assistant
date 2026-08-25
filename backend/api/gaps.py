import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, Paper
from schemas import GapAnalysisResponse
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete, GAP_ANALYSIS_SYSTEM

router = APIRouter(prefix="/gaps", tags=["research-gaps"])


@router.post("/{paper_id}", response_model=GapAnalysisResponse)
def find_gaps(paper_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    context = "\n\n".join(c["text"] for c in query_paper(paper_id, "limitations future work dataset experiments conclusion", top_k=10))
    raw = complete(GAP_ANALYSIS_SYSTEM, f"Paper: {paper.title}\n\n{context}", max_tokens=700)

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {k: [] for k in ["missing_experiments", "dataset_problems", "future_opportunities", "weaknesses", "open_problems"]}

    return GapAnalysisResponse(**parsed)
