import json,re
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,Paper
from schemas import QuizRequest,QuizResponse,QuizQuestion
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete
router=APIRouter(prefix="/quiz",tags=["quiz"])
SYSTEM="Return ONLY valid JSON: {\"questions\":[{\"question\":\"...\",\"options\":[\"A\",\"B\",\"C\",\"D\"],\"answer\":\"...\",\"explanation\":\"...\"}]}. Questions must be answerable from the excerpts."
@router.post("",response_model=QuizResponse)
def quiz(payload:QuizRequest,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    p=db.query(Paper).filter(Paper.id==payload.paper_id,Paper.owner_id==current_user.id).first()
    if not p: raise HTTPException(404,"Paper not found")
    if payload.count<1 or payload.count>30: raise HTTPException(400,"count must be 1-30")
    ctx="\n\n".join(c["text"] for c in query_paper(p.id,"key concepts methodology findings limitations",top_k=10))
    raw=complete(SYSTEM,f"Create {payload.count} {payload.difficulty} questions for {p.title}.\n{ctx}",max_tokens=2200)
    try: data=json.loads(raw)
    except Exception:
        m=re.search(r'\{.*\}',raw,re.S); data=json.loads(m.group(0)) if m else {"questions":[]}
    return QuizResponse(questions=[QuizQuestion(**q) for q in data.get("questions",[])])
