"""Patient and partner CRUD schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class PatientBase(BaseModel):
    patient_code: Optional[str] = None
    full_name: str = Field(..., min_length=2, max_length=140)
    age: int = Field(..., ge=0, le=120)
    gender: str = Field(..., min_length=1, max_length=32)
    contact_phone: Optional[str] = ""
    contact_email: Optional[str] = ""
    address: Optional[str] = ""

    partner_name: Optional[str] = ""
    partner_age: Optional[int] = Field(None, ge=0, le=120)
    partner_gender: Optional[str] = "Male"
    partner_medical_history: Optional[str] = ""

    known_genetic_conditions: Optional[str] = "None documented"
    carrier_status: Optional[str] = "Unknown"
    partner_carrier_status: Optional[str] = "Unknown"
    genetic_test_results: Optional[str] = "Pending confirmatory testing"
    unknown_genetic_status: Optional[str] = ""
    family_history: Optional[str] = ""
    primary_condition_interest: Optional[str] = "beta_thalassemia"
    assessment_status: Optional[str] = "Requires Review"


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=140)
    age: Optional[int] = Field(None, ge=0, le=120)
    gender: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    address: Optional[str] = None

    partner_name: Optional[str] = None
    partner_age: Optional[int] = Field(None, ge=0, le=120)
    partner_gender: Optional[str] = None
    partner_medical_history: Optional[str] = None

    known_genetic_conditions: Optional[str] = None
    carrier_status: Optional[str] = None
    partner_carrier_status: Optional[str] = None
    genetic_test_results: Optional[str] = None
    unknown_genetic_status: Optional[str] = None
    family_history: Optional[str] = None
    primary_condition_interest: Optional[str] = None
    assessment_status: Optional[str] = None


class PatientResponse(PatientBase):
    id: int
    patient_code: str
    created_by_doctor_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
