"""Encrypted clinician notes & clinical review approval ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from database.connection import Base


class ClinicalNote(Base):
    __tablename__ = "clinical_notes"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    screening_stage = Column(String(64), default="pre_conception_carrier_screening")
    review_status = Column(String(40), default="Clinician Reviewed")
    note_text = Column(Text, nullable=False)  # Stored AES-256-GCM encrypted
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
