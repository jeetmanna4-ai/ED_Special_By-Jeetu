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
