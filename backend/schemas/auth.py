"""Authentication and doctor profile schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class DoctorRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    specialty: Optional[str] = "Clinical Genetics & Pre-Conception Care"
    medical_license_id: Optional[str] = "DEMO-MED-NEW"
    clinic_name: Optional[str] = "GeneBridge Academic Genetics Center"
    phone: Optional[str] = "+1-555-0199"


class DoctorLoginRequest(BaseModel):
    email: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class DoctorProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    specialty: Optional[str] = None
    medical_license_id: Optional[str] = None
    clinic_name: Optional[str] = None
    phone: Optional[str] = None


class DoctorResponse(BaseModel):
    id: int
    full_name: str
    email: str
    specialty: str
    medical_license_id: str
    clinic_name: str
    phone: str
    is_demo: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    doctor: DoctorResponse
    prototype_notice: str = (
        "Academic MVP authentication. Use seeded demo credentials for evaluation; "
        "not intended for production clinical deployment."
    )
