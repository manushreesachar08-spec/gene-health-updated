"""Doctor account ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from database.connection import Base


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, index=True, nullable=False)
    hashed_password = Column(String(256), nullable=False)
    specialty = Column(String(120), default="Clinical Genetics & Pre-Conception Care")
    medical_license_id = Column(String(80), default="DEMO-MED-001")
    clinic_name = Column(String(160), default="GeneBridge Academic Genetics Center")
    phone = Column(String(40), default="+1-555-0100")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
