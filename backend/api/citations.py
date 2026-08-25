from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, Paper, Citation
from schemas import CitationRequest, CitationResponse
from auth.auth import get_current_user
from rag.llm_service import complete, CITATION_SYSTEM

router = APIRouter(prefix="/citations", tags=["citations"])


@router.post("", response_model=CitationResponse)
def generate_citations(payload: CitationRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == payload.paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    refs_hint = "\n".join((paper.metadata_json or {}).get("references_raw", [])[:5])
    citations = {}
    for style in payload.styles:
        prompt = (
            f"Title: {paper.title}\nFilename: {paper.filename}\n"
            f"Sample references found in the document (for author/year context, may be unrelated):\n{refs_hint}\n\n"
            f"Produce a {style.upper()} citation for THIS paper (title above). "
            f"If author/year cannot be determined, use placeholders like [Author] and [Year]."
        )
        formatted = complete(CITATION_SYSTEM, prompt, max_tokens=200)
        citations[style] = formatted
        db.add(Citation(paper_id=paper.id, style=style, formatted=formatted))
    db.commit()

    return CitationResponse(citations=citations)


@router.get("/{paper_id}/references")
def extracted_references(paper_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Returns the raw references list extracted from the paper's bibliography section."""
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return {"references": (paper.metadata_json or {}).get("references_raw", [])}
