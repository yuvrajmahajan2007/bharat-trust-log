from typing import Any, Dict, Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()


def build_engine_kwargs(database_url: str) -> Dict[str, Any]:
    """Build SQLAlchemy engine kwargs appropriate for SQLite or PostgreSQL."""
    if database_url.startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False},
            "pool_pre_ping": True,
        }
    return {
        "pool_pre_ping": True,
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_timeout": settings.DB_POOL_TIMEOUT,
        "pool_recycle": settings.DB_POOL_RECYCLE,
    }


engine = create_engine(settings.DATABASE_URL, **build_engine_kwargs(settings.DATABASE_URL))

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it closes after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_sqlite_additive_columns(target_engine: Any = None) -> None:
    """Safely add nullable additive columns to pre-existing SQLite dev/test tables."""
    eng = target_engine or engine
    if not str(eng.url).startswith("sqlite"):
        return
    insp = inspect(eng)
    if "government_records" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("government_records")}
        if "claimed_issue_date" not in cols:
            with eng.begin() as conn:
                conn.execute(text("ALTER TABLE government_records ADD COLUMN claimed_issue_date DATE"))
        if "holder_token_hash" not in cols:
            with eng.begin() as conn:
                conn.execute(text("ALTER TABLE government_records ADD COLUMN holder_token_hash VARCHAR(64)"))


def check_database_connection() -> bool:
    """Verify that the database is reachable and responds to a simple query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
