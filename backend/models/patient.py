"""Patient and partner ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from database.connection import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    patient_code = Column(String(32), unique=True, index=True, nullable=False)
    full_name = Column(String(140), nullable=False, index=True)
    age = Column(Integer, nullable=False)
    gender = Column(String(32), nullable=False)
    contact_phone = Column(String(40), default="")
    contact_email = Column(String(140), default="")
    address = Column(String(240), default="")

    # Partner details
    partner_name = Column(String(140), default="")
    partner_age = Column(Integer, nullable=True)
    partner_gender = Column(String(32), default="Male")
    partner_medical_history = Column(Text, default="")

    # Genetic information (synthetic / clinical summary)
    known_genetic_conditions = Column(Text, default="None documented")
    carrier_status = Column(String(80), default="Unknown")
    partner_carrier_status = Column(String(80), default="Unknown")
    genetic_test_results = Column(Text, default="Pending confirmatory testing")
    unknown_genetic_status = Column(Text, default="")
    family_history = Column(Text, default="")
    primary_condition_interest = Column(String(80), default="beta_thalassemia")
    assessment_status = Column(String(40), default="Requires Review", index=True)

    created_by_doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    family_members = relationship(
        "FamilyMember", back_populates="patient", cascade="all, delete-orphan"
    )
    assessments = relationship(
        "Assessment", back_populates="patient", cascade="all, delete-orphan"
    )
