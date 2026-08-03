"""
SQLAlchemy engine + session dependency.

Every table added from Phase 1 onward must carry `tenant_id` (except
`Organization` itself) — see Build Bible §3. `Base` here is the documented
base model class referenced by that phase.
"""
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

engine = create_engine(settings.db_url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Base class for all ORM models. New tables must include tenant_id."""
    pass


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
