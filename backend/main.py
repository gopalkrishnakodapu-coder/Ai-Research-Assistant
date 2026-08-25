from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from database import Base, engine
import models  # noqa: F401 -- ensures models are registered before create_all

from auth.auth import router as auth_router
from api.papers import router as papers_router
from api.chat import router as chat_router
from api.summarize import router as summarize_router
from api.compare import router as compare_router
from api.citations import router as citations_router
from api.gaps import router as gaps_router
from api.search import router as search_router
from api.literature import router as literature_router
from api.quiz import router as quiz_router
from api.mindmap import router as mindmap_router
from api.writing import router as writing_router
from api.notes import router as notes_router

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="Full-stack GenAI research platform: RAG chat, summarization, "
                 "comparison, citation generation, and research gap analysis over uploaded papers.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # For production use Alembic migrations instead of create_all.
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


app.include_router(auth_router)
app.include_router(papers_router)
app.include_router(chat_router)
app.include_router(summarize_router)
app.include_router(compare_router)
app.include_router(citations_router)
app.include_router(gaps_router)
app.include_router(search_router)
app.include_router(literature_router)
app.include_router(quiz_router)
app.include_router(mindmap_router)
app.include_router(writing_router)
app.include_router(notes_router)
