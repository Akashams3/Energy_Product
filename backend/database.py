"""
database.py — Database connection and session setup for WattWise AI.
Uses SQLite via SQLAlchemy ORM.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# SQLite database file stored in the backend directory
DATABASE_URL = "sqlite:///./wattwise.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # Required for SQLite with FastAPI
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependency generator for FastAPI routes.
    Yields a database session and ensures cleanup on request completion.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
