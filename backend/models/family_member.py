"""Three-generation family member ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from database.connection import Base


class FamilyMember(Base):
    __tablename__ = "family_members"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    relationship_type = Column(String(80), nullable=False)
    lineage = Column(String(32), nullable=False)  # maternal | paternal | patient | partner
    generation = Column(Integer, nullable=False)  # 1 = grandparents, 2 = parents, 3 = patient/partner
    known_condition = Column(String(140), default="None reported")
    genetic_status = Column(
        String(40), nullable=False, default="unknown"
    )  # affected | confirmed_carrier | no_known_condition | unknown
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    patient = relationship("Patient", back_populates="family_members")
