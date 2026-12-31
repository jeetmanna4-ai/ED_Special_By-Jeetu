import logging
from urllib.parse import urlparse
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base
from ..config import settings

_db_logger = logging.getLogger("security.db")


def _build_engine():
    url = settings.DATABASE_URL
    if not url.startswith("sqlite"):
        try:
            connect_args = {"connect_timeout": 5}
            parsed = urlparse(url)
            if settings.DB_SSL_MODE:
                connect_args["sslmode"] = settings.DB_SSL_MODE
            elif settings.is_production and "sslmode=" not in url.lower() and (parsed.hostname or "") not in ("localhost", "127.0.0.1"):
                connect_args["sslmode"] = "require"
            pg_engine = create_engine(
                url,
                pool_pre_ping=True,
                pool_recycle=1800,
                connect_args=connect_args,
            )
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return pg_engine
        except Exception:
            _db_logger.warning("Primary database connection unavailable; falling back to local SQLite.")
            url = "sqlite:///./ed3dlab.db"
    return create_engine(url, connect_args={"check_same_thread": False})


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema_migrations() -> None:
    Base.metadata.create_all(bind=engine)
    try:
        insp = inspect(engine)
        if "saved_solutions" in insp.get_table_names():
            cols = {c["name"] for c in insp.get_columns("saved_solutions")}
            if "owner_token_hash" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE saved_solutions ADD COLUMN owner_token_hash VARCHAR(64)"))
    except Exception:
        _db_logger.warning("Could not verify optional saved_solutions migration column.")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
