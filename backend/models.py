"""
SQLAlchemy ORM models -- mirrors the "Database Tables" section of the spec:
Users, Papers, Embeddings(metadata), Chats, LiteratureReviews, Summaries,
Bookmarks, Notes, Citations, History.
"""
import uuid
import datetime as dt
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Integer, Float, Boolean, JSON
from sqlalchemy.orm import relationship
from database import Base


def gen_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=True)  # null if OAuth-only
    full_name = Column(String, nullable=True)
    google_id = Column(String, nullable=True, unique=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    papers = relationship("Paper", back_populates="owner", cascade="all, delete-orphan")
    chats = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class Paper(Base):
    __tablename__ = "papers"
    id = Column(String, primary_key=True, default=gen_uuid)
    owner_id = Column(String, ForeignKey("users.id"))
    title = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String)  # pdf, docx, txt
    num_pages = Column(Integer, default=0)
    status = Column(String, default="processing")  # processing, ready, failed
    raw_text_path = Column(String, nullable=True)
    metadata_json = Column(JSON, default=dict)  # authors, year, keywords, dataset info etc.
    collection_name = Column(String, nullable=True)  # chroma collection for this paper
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    owner = relationship("User", back_populates="papers")
    summaries = relationship("Summary", back_populates="paper", cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="paper", cascade="all, delete-orphan")
    notes = relationship("Note", back_populates="paper", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chats"
    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"))
    paper_id = Column(String, ForeignKey("papers.id"), nullable=True)
    role = Column(String)  # user | assistant
    content = Column(Text)
    sources = Column(JSON, default=list)  # [{page, chunk_id, score, snippet}]
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="chats")


class Summary(Base):
    __tablename__ = "summaries"
    id = Column(String, primary_key=True, default=gen_uuid)
    paper_id = Column(String, ForeignKey("papers.id"))
    mode = Column(String)  # one_sentence, abstract, technical, beginner, section_wise
    content = Column(Text)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    paper = relationship("Paper", back_populates="summaries")


class Citation(Base):
    __tablename__ = "citations"
    id = Column(String, primary_key=True, default=gen_uuid)
    paper_id = Column(String, ForeignKey("papers.id"))
    style = Column(String)  # apa, ieee, mla, chicago, bibtex
    formatted = Column(Text)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    paper = relationship("Paper", back_populates="citations")


class Note(Base):
    __tablename__ = "notes"
    id = Column(String, primary_key=True, default=gen_uuid)
    paper_id = Column(String, ForeignKey("papers.id"))
    user_id = Column(String, ForeignKey("users.id"))
    page_number = Column(Integer, nullable=True)
    content = Column(Text)
    is_bookmark = Column(Boolean, default=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    paper = relationship("Paper", back_populates="notes")


class LiteratureReview(Base):
    __tablename__ = "literature_reviews"
    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"))
    title = Column(String)
    paper_ids = Column(JSON, default=list)
    content = Column(Text)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
