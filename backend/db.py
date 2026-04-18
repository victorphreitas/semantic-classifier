"""
db.py — SQLAlchemy engine, session factory, and declarative base.

DATABASE_URL is read from the environment at import time.
Default points to a local PostgreSQL database named complaint_intelligence.

All ORM models import Base from here; all application code acquires sessions
via get_db() (FastAPI dependency) or SessionLocal() (scripts / persistence hooks).
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://localhost/complaint_intelligence",
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,   # heartbeat check before each connection is used
    pool_size=10,
    max_overflow=20,
    echo=False,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """
    FastAPI dependency: yields a scoped DB session and closes it after the request.

    Usage in route handlers:
        db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
