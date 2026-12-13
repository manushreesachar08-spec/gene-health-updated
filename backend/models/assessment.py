"""Genetic risk assessment ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from database.connection import Base


class Assessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)

    condition_key = Column(String(80), nullable=False)
    condition_name = Column(String(140), nullable=False)
    inheritance_pattern = Column(String(80), nullable=False)

    mother_status = Column(String(60), nullable=False)
    father_status = Column(String(60), nullable=False)
    mother_genotype = Column(String(16), default="Unknown")
    father_genotype = Column(String(16), default="Unknown")

    affected_probability = Column(Float, nullable=True)
    carrier_probability = Column(Float, nullable=True)
    unaffected_non_carrier_probability = Column(Float, nullable=True)

    status = Column(String(50), nullable=False, default="Requires Review")
    missing_information = Column(Text, default="")
    result_summary = Column(Text, default="")
    punnett_json = Column(Text, default="{}")
    screening_options_json = Column(Text, default="[]")
    assumptions_limitations_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    patient = relationship("Patient", back_populates="assessments")
