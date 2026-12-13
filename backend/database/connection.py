"""SQLite database connection and session management for GeneBridge AI."""

import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("GENEBRIDGE_DB_PATH", str(BASE_DIR / "genebridge.db")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Provide a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Import all ORM models and create tables if they do not exist."""
    from models import (  # noqa: F401
        assessment,
        audit_log,
        clinical_note,
        consent,
        doctor,
        family_member,
        patient,
        patient_account,
        patient_report,
    )

    Base.metadata.create_all(bind=engine)
