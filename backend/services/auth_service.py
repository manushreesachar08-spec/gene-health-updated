"""Authentication, role-based access control, and consent verification utilities."""

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database.connection import get_db
from models.consent import DoctorPatientConsent
from models.doctor import Doctor
from models.patient_account import PatientAccount

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 8

bearer_scheme = HTTPBearer(auto_error=False)


def _get_jwt_secret() -> str:
    secret = os.environ.get("GENEBRIDGE_JWT_SECRET", "").strip()
    if secret:
        return secret
    if os.environ.get("ENVIRONMENT", "development").lower() == "production":
        raise RuntimeError("GENEBRIDGE_JWT_SECRET must be set when ENVIRONMENT=production.")
    return "genebridge-academic-dev-jwt-secret-2026"


def is_demo_auth_enabled() -> bool:
    if os.environ.get("ENVIRONMENT", "development").lower() == "production":
        return os.environ.get("ENABLE_DEMO_AUTH", "false").lower() == "true"
    return os.environ.get("ENABLE_DEMO_AUTH", "true").lower() == "true"


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        scheme, salt, expected_hex = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", plain_password.encode("utf-8"), salt.encode("utf-8"), 120_000
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except ValueError:
        return False


def create_access_token(
    subject_id: int,
    email: str,
    role: str = "doctor",
    patient_id: Optional[int] = None,
) -> str:
    """Create a short-lived signed JWT token encoding the user's role."""
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": str(subject_id),
        "email": email,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=TOKEN_EXPIRE_HOURS)).timestamp()),
    }
    if patient_id is not None:
        payload["patient_id"] = patient_id
    return jwt.encode(payload, _get_jwt_secret(), algorithm=JWT_ALGORITHM)


def _decode_token(credentials: Optional[HTTPAuthorizationCredentials]) -> Dict[str, Any]:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )
    try:
        payload = jwt.decode(credentials.credentials, _get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token. Please sign in again.",
        )


def get_current_doctor(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Doctor:
    """Require an authenticated Doctor JWT (blocks Patient tokens from doctor endpoints)."""
    payload = _decode_token(credentials)
    role = payload.get("role", "doctor")
    if role != "doctor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Clinician role required to access this endpoint.",
        )
    try:
        doctor_id = int(payload.get("sub", 0))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token subject.")

    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=401, detail="Doctor account not found.")
    return doctor


def get_current_patient_account(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> PatientAccount:
    """Require an authenticated Patient Portal JWT."""
    payload = _decode_token(credentials)
    if payload.get("role") != "patient":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient portal role required.",
        )
    try:
        account_id = int(payload.get("sub", 0))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token subject.")

    account = db.query(PatientAccount).filter(PatientAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=401, detail="Patient account not found.")
    return account


def get_current_actor(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Resolve either an authenticated Doctor or Patient Portal actor."""
    payload = _decode_token(credentials)
    role = payload.get("role", "doctor")
    sub_id = int(payload.get("sub", 0))

    if role == "patient":
        acc = db.query(PatientAccount).filter(PatientAccount.id == sub_id).first()
        if not acc:
            raise HTTPException(status_code=401, detail="Patient account not found.")
        return {"role": "patient", "id": acc.id, "email": acc.email, "patient_id": acc.patient_id}

    doc = db.query(Doctor).filter(Doctor.id == sub_id).first()
    if not doc:
        raise HTTPException(status_code=401, detail="Doctor account not found.")
    return {"role": "doctor", "id": doc.id, "email": doc.email, "patient_id": None}


def verify_doctor_patient_consent(db: Session, doctor_id: int, patient_id: int) -> None:
    """Enforce consent-based doctor access to a patient record.

    - If an explicit consent row exists for (doctor_id, patient_id), its status MUST be 'granted'.
    - If a patient has any explicit consent rows (e.g., registered via Patient Portal) but none
      granted to this doctor, access is denied with 403 Forbidden.
    """
    direct = (
        db.query(DoctorPatientConsent)
        .filter(
            DoctorPatientConsent.patient_id == patient_id,
            DoctorPatientConsent.doctor_id == doctor_id,
        )
        .first()
    )
    if direct is not None:
        if direct.status != "granted":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patient has revoked consent for clinician access to this record.",
            )
        return

    any_consent_rows = (
        db.query(DoctorPatientConsent)
        .filter(DoctorPatientConsent.patient_id == patient_id)
        .count()
    )
    if any_consent_rows > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consent required: patient has not granted access to your clinician account.",
        )
