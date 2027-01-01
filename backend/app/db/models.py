from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    JSON,
)
from .session import Base


class SavedSolution(Base):
    __tablename__ = "saved_solutions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    topic = Column(String(64), nullable=False, index=True)
    question_text = Column(Text, nullable=True)
    parameters = Column(JSON, nullable=False)
    solution_data = Column(JSON, nullable=False)
    owner_token_hash = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(64), nullable=False, index=True)
    difficulty = Column(String(32), nullable=False)
    question_id = Column(String(64), nullable=False)
    status = Column(String(32), default="completed")
    score = Column(Integer, default=100)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)
    pdf_number = Column(Integer, nullable=False, index=True)
    doc_id = Column(String(32), nullable=False, unique=True, index=True)
    title = Column(String(255), nullable=False)
    author = Column(String(180), nullable=False, default="Unknown")
    filename = Column(String(255), nullable=False)
    file_sha256 = Column(String(64), nullable=False, unique=True, index=True)
    total_pages = Column(Integer, nullable=False)
    analyzed_pages = Column(Integer, nullable=False)
    visual_inspected = Column(Integer, nullable=False, default=0)
    metadata_json = Column(JSON, nullable=False, default=dict)
    ingested_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"

    id = Column(Integer, primary_key=True, index=True)
    entry_id = Column(String(96), nullable=False, unique=True, index=True)
    pdf_number = Column(Integer, nullable=False, index=True)
    source_pdf = Column(String(255), nullable=False)
    chapter = Column(String(255), nullable=False)
    topic = Column(String(64), nullable=False, index=True)
    subtopic = Column(String(255), nullable=False)
    page_numbers = Column(JSON, nullable=False, default=list)
    content_json = Column(JSON, nullable=False, default=dict)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class TopicCapability(Base):
    __tablename__ = "topic_capabilities"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(String(96), nullable=False, unique=True, index=True)
    module_number = Column(Integer, nullable=False, index=True)
    module_name = Column(String(160), nullable=False)
    topic_name = Column(String(160), nullable=False)
    subtopic = Column(String(255), nullable=False)
    implementation_status = Column(String(48), nullable=False, index=True)
    test_status = Column(String(48), nullable=False)
    spec_json = Column(JSON, nullable=False, default=dict)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
