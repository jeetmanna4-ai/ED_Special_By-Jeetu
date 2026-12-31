from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from ..config import settings

def _build_engine():
    url = settings.DATABASE_URL
    if not url.startswith("sqlite"):
        try:
            pg_engine = create_engine(url, pool_pre_ping=True)
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return pg_engine
        except Exception:
            # Fall back to local SQLite when PostgreSQL is not running
            url = "sqlite:///./ed3dlab.db"
    return create_engine(url, connect_args={"check_same_thread": False})

engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
