from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,Paper,Note
from schemas import NoteCreate,NoteOut
from auth.auth import get_current_user
router=APIRouter(prefix="/notes",tags=["notes"])
def own(paper_id,db,user):
    p=db.query(Paper).filter(Paper.id==paper_id,Paper.owner_id==user.id).first()
    if not p: raise HTTPException(404,"Paper not found")
    return p
@router.get("/{paper_id}",response_model=list[NoteOut])
def list_notes(paper_id:str,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    own(paper_id,db,current_user); return db.query(Note).filter(Note.paper_id==paper_id,Note.user_id==current_user.id).order_by(Note.created_at.desc()).all()
@router.post("/{paper_id}",response_model=NoteOut)
def create_note(paper_id:str,payload:NoteCreate,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    own(paper_id,db,current_user); n=Note(paper_id=paper_id,user_id=current_user.id,**payload.model_dump()); db.add(n); db.commit(); db.refresh(n); return n
@router.delete("/{note_id}")
def delete_note(note_id:str,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    n=db.query(Note).filter(Note.id==note_id,Note.user_id==current_user.id).first()
    if not n: raise HTTPException(404,"Note not found")
    db.delete(n); db.commit(); return {"status":"deleted"}
