"""Family member schemas."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


LineageType = Literal["maternal", "paternal", "patient", "partner"]
GeneticStatusType = Literal["affected", "confirmed_carrier", "no_known_condition", "unknown"]


class FamilyMemberCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    relationship_type: str = Field(..., min_length=1, max_length=80)
    lineage: LineageType
    generation: int = Field(..., ge=1, le=3)
    known_condition: Optional[str] = "None reported"
    genetic_status: GeneticStatusType = "unknown"
    notes: Optional[str] = ""


class FamilyMemberUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    relationship_type: Optional[str] = None
    lineage: Optional[LineageType] = None
    generation: Optional[int] = Field(None, ge=1, le=3)
    known_condition: Optional[str] = None
    genetic_status: Optional[GeneticStatusType] = None
    notes: Optional[str] = None


class FamilyMemberResponse(FamilyMemberCreate):
    id: int
    patient_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
