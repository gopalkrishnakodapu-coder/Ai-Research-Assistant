from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
import datetime as dt


# ---- Auth ----
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str]

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---- Papers ----
class PaperOut(BaseModel):
    id: str
    title: str
    filename: str
    file_type: str
    num_pages: int
    status: str
    metadata_json: dict
    created_at: dt.datetime

    class Config:
        from_attributes = True


# ---- Chat ----
class ChatRequest(BaseModel):
    paper_id: Optional[str] = None  # None = search across all of the user's papers
    message: str


class SourceRef(BaseModel):
    paper_id: str
    paper_title: str
    page: Optional[int] = None
    snippet: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceRef]
    confidence: float


# ---- Summarize ----
class SummarizeRequest(BaseModel):
    paper_id: str
    mode: str = "abstract"  # one_sentence, abstract, technical, beginner, section_wise


class SummarizeResponse(BaseModel):
    mode: str
    content: str


# ---- Compare ----
class CompareRequest(BaseModel):
    paper_id_a: str
    paper_id_b: str


class CompareResponse(BaseModel):
    table: dict  # {parameter: {paper_a: val, paper_b: val}}
    narrative: str


# ---- Citations ----
class CitationRequest(BaseModel):
    paper_id: str
    styles: List[str] = ["apa", "bibtex"]


class CitationResponse(BaseModel):
    citations: dict  # {style: formatted_string}


# ---- Research gaps ----
class GapAnalysisResponse(BaseModel):
    missing_experiments: List[str]
    dataset_problems: List[str]
    future_opportunities: List[str]
    weaknesses: List[str]
    open_problems: List[str]


# ---- Literature review / quiz / mind map / writing ----
class LiteratureReviewRequest(BaseModel):
    paper_ids: List[str]
    title: str = "Literature Review"
    research_question: Optional[str] = None

class LiteratureReviewResponse(BaseModel):
    id: str
    title: str
    paper_ids: List[str]
    content: str

class QuizRequest(BaseModel):
    paper_id: str
    count: int = 10
    difficulty: str = "mixed"

class QuizQuestion(BaseModel):
    question: str
    options: List[str]
    answer: str
    explanation: str

class QuizResponse(BaseModel):
    questions: List[QuizQuestion]

class MindMapRequest(BaseModel):
    paper_id: str

class MindMapResponse(BaseModel):
    nodes: List[dict]
    edges: List[dict]

class WritingRequest(BaseModel):
    paper_ids: List[str] = []
    task: str
    instructions: Optional[str] = None

class WritingResponse(BaseModel):
    content: str

class NoteCreate(BaseModel):
    content: str
    page_number: Optional[int] = None
    is_bookmark: bool = False

class NoteOut(BaseModel):
    id: str
    paper_id: str
    user_id: str
    page_number: Optional[int]
    content: str
    is_bookmark: bool
    created_at: dt.datetime
    class Config:
        from_attributes = True
