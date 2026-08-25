# AI Research Paper Assistant

A full-stack GenAI platform for uploading, chatting with, summarizing, and
comparing research papers using Retrieval-Augmented Generation (RAG).

**Stack:** FastAPI + PostgreSQL + ChromaDB (backend) · React + TypeScript +
Tailwind (frontend) · OpenAI or Claude as the LLM provider · Docker Compose
for local orchestration.

## What's implemented end-to-end

- Email/password auth (JWT) + Google OAuth endpoint (`/auth/google`, needs `google-auth`)
- Multi-file upload (PDF / DOCX / TXT) with background text extraction and OCR fallback for scanned PDFs
- Chunking + embeddings, written to a per-paper ChromaDB collection and a global collection
- RAG chat with page-cited answers, scoped to one paper or across all of a user's papers (semantic search)
- Multi-mode summarization (one-sentence, abstract, technical, beginner, section-wise)
- Two-paper comparison (dataset, algorithm, accuracy, limitations, future work) as a structured table + narrative
- Citation generation (APA, IEEE, MLA, Chicago, BibTeX) from extracted reference metadata
- Research gap analysis (missing experiments, dataset problems, future opportunities, weaknesses, open problems)
- Dashboard with paper list, live processing status, and basic stats
- Dockerized: Postgres, Redis, backend, frontend, behind docker-compose

## Added in this completed version

- Multi-paper literature review generation with research-question support
- Flashcard-style MCQ quiz generation with answers and explanations
- JSON mind-map generation from a paper
- Academic writing assistant for proposals, abstracts, sections, and other research drafts
- Paper reader with extracted full text and per-user notes/bookmarks API
- Research Tools UI for summarization, comparison, citations, gaps, quizzes, mind maps, and writing
- Paper reader route from the dashboard
- Owner-scoped global semantic search to prevent cross-user retrieval leakage
- Safer upload filenames and background processing with a fresh database session
- Google OAuth dependency included in backend requirements

## Remaining production extensions

These are in the original spec but are the next things to add, and the
architecture (per-paper vector collections, `models.py`, `llm_service.py`)
was designed so each slots in without refactoring:

- Figure/formula explanation still needs PDF image extraction plus a vision-capable model
- Admin analytics dashboard is still intentionally out of the user-facing app
- S3-backed storage is still an optional production deployment task
- For high-scale processing, replace FastAPI background tasks with Celery/RQ workers

## Project structure

```
AI-Research-Assistant/
  backend/
    api/            # papers, chat, summarize, compare, citations, gaps, search
    auth/           # JWT + Google OAuth
    rag/            # pdf_processing, embeddings (chunking + ChromaDB), llm_service
    models.py       # SQLAlchemy models
    schemas.py      # Pydantic request/response models
    main.py         # FastAPI app, router wiring
  frontend/
    src/
      pages/        # Login, Register, Dashboard, Upload, Chat
      components/   # Layout (sidebar nav)
      context/      # AuthContext
      services/     # api.ts (typed axios client)
  docker-compose.yml
```

## Running locally (without Docker)

**Backend**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY or ANTHROPIC_API_KEY
uvicorn main:app --reload
```
This creates tables automatically on startup (`Base.metadata.create_all`).
Requires a running Postgres instance matching `DATABASE_URL` in `.env`
(easiest: `docker run -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=research_assistant postgres:16-alpine`).

**Frontend**
```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_URL=http://localhost:8000
npm run dev
```
Visit `http://localhost:5173`.

## Running with Docker Compose

```bash
cp backend/.env.example backend/.env   # fill in your LLM API key
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend docs (Swagger/OpenAPI): http://localhost:8000/docs

## Switching LLM provider

Set `LLM_PROVIDER=openai` or `LLM_PROVIDER=claude` in `backend/.env`. All
generation calls go through `rag/llm_service.py:complete()`, so this is the
only place that needs to change to add another provider (e.g. Llama via a
local endpoint, Gemini).

## API reference

Full interactive docs are auto-generated at `/docs` (Swagger UI) once the
backend is running. Key endpoints:

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Create account |
| POST | `/auth/login` | Get JWT |
| POST | `/papers/upload` | Upload PDF/DOCX/TXT, kicks off background processing |
| GET | `/papers` | List your papers |
| POST | `/chat` | RAG chat, scoped to one paper or all papers |
| POST | `/summarize` | Generate a summary in a given mode |
| POST | `/compare` | Compare two papers |
| POST | `/citations` | Generate citations in requested styles |
| POST | `/gaps/{paper_id}` | Research gap analysis |
| GET | `/search?q=...` | Owner-scoped semantic search |
| POST | `/literature/review` | Generate a literature review across selected papers |
| POST | `/quiz` | Generate MCQ quiz questions |
| POST | `/mindmap` | Generate a paper mind map as nodes/edges |
| POST | `/writing` | Generate an academic research draft |
| GET | `/papers/{id}/content` | Read extracted paper text |
| GET/POST | `/notes/{paper_id}` | List/create notes and bookmarks |

## Notes on this being a resume/portfolio project

- Text extraction, chunking, and embeddings run as a FastAPI `BackgroundTask`
  for simplicity. For real production load, swap this for Celery + Redis
  (the `REDIS_URL` config is already there) so processing survives server
  restarts and can be scaled independently of the API.
- `Base.metadata.create_all` is used for convenience; for production, switch
  to Alembic migrations (already a dependency in `requirements.txt`).
- The reference/citation extraction is heuristic (regex-based section
  detection); it's designed to hand a "best effort" reference list to the
  LLM rather than parse citations perfectly itself.
