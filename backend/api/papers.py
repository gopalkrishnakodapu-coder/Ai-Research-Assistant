import os
import shutil
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from database import get_db, SessionLocal
from models import User, Paper
from schemas import PaperOut
from auth.auth import get_current_user
from rag.pdf_processing import extract_document, detect_file_type
from rag.embeddings import index_paper
from config import get_settings

router = APIRouter(prefix="/papers", tags=["papers"])
settings = get_settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


def _process_paper(paper_id: str):
    db = SessionLocal()
    """Runs in the background after upload: extract text -> chunk -> embed.
    In production this would be a Celery/RQ task; kept as a BackgroundTask
    here to keep the stack simple."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        return
    try:
        extracted = extract_document(paper.file_path, paper.file_type)
        paper.num_pages = extracted["num_pages"]
        paper.metadata_json = {
            **(paper.metadata_json or {}),
            "references_raw": extracted["references"][:50],
        }
        raw_path = os.path.join(settings.UPLOAD_DIR, f"{paper.id}.txt")
        with open(raw_path, "w", encoding="utf-8") as raw_file:
            raw_file.write(extracted["text"])
        paper.raw_text_path = raw_path
        collection_name = index_paper(paper.id, paper.title, extracted["pages"], paper.owner_id)
        paper.collection_name = collection_name
        paper.status = "ready"
    except Exception as e:
        paper.status = "failed"
        paper.metadata_json = {**(paper.metadata_json or {}), "error": str(e)}
        db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=PaperOut)
def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        file_type = detect_file_type(file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    paper_id = str(uuid.uuid4())
    safe_filename = os.path.basename(file.filename or "upload")
    dest_path = os.path.join(settings.UPLOAD_DIR, f"{paper_id}_{safe_filename}")
    with open(dest_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    paper = Paper(
        id=paper_id,
        owner_id=current_user.id,
        title=os.path.splitext(file.filename)[0],
        filename=file.filename,
        file_path=dest_path,
        file_type=file_type,
        status="processing",
        metadata_json={},
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)

    background_tasks.add_task(_process_paper, paper.id)
    return paper


@router.get("", response_model=list[PaperOut])
def list_papers(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Paper).filter(Paper.owner_id == current_user.id).order_by(Paper.created_at.desc()).all()


@router.get("/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@router.delete("/{paper_id}")
def delete_paper(paper_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == current_user.id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    for path in [paper.file_path, paper.raw_text_path]:
        if path and os.path.exists(path):
            os.remove(path)
    db.delete(paper)
    db.commit()
    return {"status": "deleted"}


@router.get("/{paper_id}/content")
def paper_content(paper_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == current_user.id).first()
    if not paper: raise HTTPException(status_code=404, detail="Paper not found")
    if not paper.raw_text_path or not os.path.exists(paper.raw_text_path):
        raise HTTPException(status_code=409, detail="Paper text is not ready")
    with open(paper.raw_text_path, "r", encoding="utf-8", errors="ignore") as f:
        text=f.read()
    return {"paper_id":paper.id,"title":paper.title,"content":text}
