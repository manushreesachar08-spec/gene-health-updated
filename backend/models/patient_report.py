"""Synthetic patient report upload ORM model (encrypted summary)."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from database.connection import Base


class PatientReportUpload(Base):
    __tablename__ = "patient_report_uploads"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    file_name = Column(String(160), nullable=False)
    file_type = Column(String(40), nullable=False)
    summary_text = Column(Text, default="")  # Stored AES-256-GCM encrypted
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
