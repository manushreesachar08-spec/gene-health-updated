"""Doctor authentication, profile, rate limiting, and demo configuration routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.connection import get_db
from models.doctor import Doctor
from schemas.auth import (
    AuthTokenResponse,
    DoctorLoginRequest,
    DoctorProfileUpdate,
    DoctorRegisterRequest,
    DoctorResponse,
    ForgotPasswordRequest,
)
from security.rate_limit import login_rate_limiter
from services.audit_service import record_audit_event
from services.auth_service import (
    create_access_token,
    get_current_doctor,
    hash_password,
    is_demo_auth_enabled,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.get("/config")
def get_auth_config():
    """Return environment-aware demo authentication availability."""
    return {
        "demo_auth_enabled": is_demo_auth_enabled(),
        "roles_supported": ["doctor", "patient"],
    }


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_doctor(payload: DoctorRegisterRequest, db: Session = Depends(get_db)):
    """Register a new doctor account (passwords hashed with PBKDF2-HMAC-SHA256)."""
    normalized_email = payload.email.strip().lower()
    existing = db.query(Doctor).filter(Doctor.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    doctor = Doctor(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        specialty=payload.specialty or "Clinical Genetics & Pre-Conception Care",
        medical_license_id=payload.medical_license_id or "DEMO-MED-NEW",
        clinic_name=payload.clinic_name or "GeneBridge Academic Genetics Center",
        phone=payload.phone or "+1-555-0199",
        is_demo=False,
    )
    db.add(doctor)
    db.commit()
    db.refresh(doctor)

    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=doctor.id,
        actor_email=doctor.email,
        action="doctor_register",
        resource_type="doctor",
        resource_id=str(doctor.id),
    )

    token = create_access_token(doctor.id, doctor.email, role="doctor")
    return AuthTokenResponse(access_token=token, doctor=DoctorResponse.model_validate(doctor))


@router.post("/login", response_model=AuthTokenResponse)
def login_doctor(payload: DoctorLoginRequest, db: Session = Depends(get_db)):
    """Authenticate a doctor account with rate limiting and issue a Bearer JWT token."""
    normalized_email = payload.email.strip().lower()
    login_rate_limiter.check_and_record(f"doctor:{normalized_email}")

    doctor = db.query(Doctor).filter(Doctor.email == normalized_email).first()
    if not doctor or not verify_password(payload.password, doctor.hashed_password):
        record_audit_event(
            db,
            actor_role="doctor",
            actor_id=None,
            actor_email=normalized_email,
            action="doctor_login",
            resource_type="doctor",
            outcome="failed",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if doctor.is_demo and not is_demo_auth_enabled():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo login is disabled in public production deployments.",
        )

    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=doctor.id,
        actor_email=doctor.email,
        action="doctor_login",
        resource_type="doctor",
        resource_id=str(doctor.id),
    )

    token = create_access_token(doctor.id, doctor.email, role="doctor")
    return AuthTokenResponse(access_token=token, doctor=DoctorResponse.model_validate(doctor))


@router.get("/me", response_model=DoctorResponse)
def get_me(current_doctor: Doctor = Depends(get_current_doctor)):
    """Return the authenticated doctor profile."""
    return current_doctor


@router.put("/profile", response_model=DoctorResponse)
def update_profile(
    payload: DoctorProfileUpdate,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Update the authenticated doctor profile."""
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_doctor, field, value)
    db.commit()
    db.refresh(current_doctor)
    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="doctor_profile_update",
        resource_type="doctor",
        resource_id=str(current_doctor.id),
    )
    return current_doctor


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    """Academic MVP placeholder for password reset workflow."""
    return {
        "status": "demo_notice",
        "message": (
            f"Password reset flow simulated for {payload.email}. "
            "Email delivery is disabled in this local academic prototype."
        ),
    }
