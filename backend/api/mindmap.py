import json,re
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,Paper
from schemas import MindMapRequest,MindMapResponse
from auth.auth import get_current_user
from rag.embeddings import query_paper
from rag.llm_service import complete
router=APIRouter(prefix="/mindmap",tags=["mindmap"])
SYSTEM="Return ONLY JSON {\"nodes\":[{\"id\":\"...\",\"label\":\"...\"}],\"edges\":[{\"source\":\"...\",\"target\":\"...\"}]}. Make one root, 4-8 topic nodes, and useful child nodes."
@router.post("",response_model=MindMapResponse)
def mindmap(payload:MindMapRequest,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    p=db.query(Paper).filter(Paper.id==payload.paper_id,Paper.owner_id==current_user.id).first()
    if not p: raise HTTPException(404,"Paper not found")
    ctx="\n\n".join(c["text"] for c in query_paper(p.id,"title abstract methodology results conclusion",top_k=10))
    raw=complete(SYSTEM,f"Paper: {p.title}\n{ctx}",max_tokens=1500)
    try:data=json.loads(raw)
    except Exception:
        m=re.search(r'\{.*\}',raw,re.S); data=json.loads(m.group(0)) if m else {"nodes":[],"edges":[]}
    return MindMapResponse(**data)
