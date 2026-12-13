"""Phase 7: Patient Portal routes (registration, login, profile, consent, family, uploads, reports)."""

import re
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from database.connection import get_db
from models.assessment import Assessment
from models.clinical_note import ClinicalNote
from models.consent import DoctorPatientConsent
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from models.patient_account import PatientAccount
from models.patient_report import PatientReportUpload
from schemas.family import FamilyMemberCreate, FamilyMemberResponse
from security.encryption import decrypt_field, encrypt_field
from security.rate_limit import login_rate_limiter
from services.audit_service import record_audit_event
from services.auth_service import (
    create_access_token,
    get_current_patient_account,
    hash_password,
    is_demo_auth_enabled,
    verify_password,
)

router = APIRouter(prefix="/api/patient-portal", tags=["Patient Portal"])


class PatientRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=140)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    age: int = Field(28, ge=18, le=100)
    gender: str = "Female"
    primary_condition_interest: str = "beta_thalassemia"


class PatientLoginRequest(BaseModel):
    email: str
    password: str


class PatientProfileSelfUpdate(BaseModel):
    age: Optional[int] = Field(None, ge=18, le=100)
    gender: Optional[str] = None
    contact_phone: Optional[str] = None
    partner_name: Optional[str] = None
    partner_age: Optional[int] = Field(None, ge=18, le=100)
    partner_gender: Optional[str] = None
    partner_medical_history: Optional[str] = None
    carrier_status: Optional[str] = None
    partner_carrier_status: Optional[str] = None
    family_history: Optional[str] = None
    primary_condition_interest: Optional[str] = None


class ConsentUpdateRequest(BaseModel):
    doctor_id: int
    status: str = Field(..., pattern="^(granted|revoked)$")


class SyntheticUploadRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    file_name: str = Field(..., min_length=3, max_length=160)
    file_type: str = Field("txt", pattern="^(txt|json|csv|pdf_summary)$")
    summary_text: str = Field(..., min_length=5, max_length=5000)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_patient_account(payload: PatientRegisterRequest, db: Session = Depends(get_db)):
    """Register a synthetic Patient Portal account and initialize its Patient record."""
    normalized_email = payload.email.strip().lower()
    if db.query(PatientAccount).filter(PatientAccount.email == normalized_email).first():
        raise HTTPException(status_code=400, detail="A patient account with this email already exists.")

    last_p = db.query(Patient).order_by(Patient.id.desc()).first()
    code = f"GB-{1001 + (last_p.id if last_p else 0)}"
    while db.query(Patient).filter(Patient.patient_code == code).first():
        code = f"GB-{int(code.split('-')[1]) + 1}"

    patient = Patient(
        patient_code=code,
        full_name=payload.full_name.strip(),
        age=payload.age,
        gender=payload.gender,
        contact_email=encrypt_field(normalized_email),
        carrier_status="unknown",
        partner_carrier_status="unknown",
        primary_condition_interest=payload.primary_condition_interest,
        assessment_status="Pending Testing",
    )
    db.add(patient)
    db.flush()

    db.add(
        FamilyMember(
            patient_id=patient.id,
            name=patient.full_name,
            relationship_type="Patient",
            lineage="patient",
            generation=3,
            known_condition="None reported",
            genetic_status="unknown",
            notes="Patient self-registered profile.",
        )
    )

    account = PatientAccount(
        patient_id=patient.id,
        full_name=payload.full_name.strip(),
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        is_demo=False,
    )
    db.add(account)
    db.commit()
    db.refresh(account)

    record_audit_event(
        db,
        actor_role="patient",
        actor_id=account.id,
        actor_email=account.email,
        action="patient_register",
        resource_type="patient_account",
        resource_id=str(account.id),
    )

    token = create_access_token(
        subject_id=account.id,
        email=account.email,
        role="patient",
        patient_id=patient.id,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "patient",
        "account": {
            "id": account.id,
            "patient_id": patient.id,
            "patient_code": patient.patient_code,
            "full_name": account.full_name,
            "email": account.email,
            "is_demo": account.is_demo,
        },
    }


@router.post("/login")
def login_patient_account(payload: PatientLoginRequest, db: Session = Depends(get_db)):
    """Authenticate a Patient Portal account."""
    normalized_email = payload.email.strip().lower()
    login_rate_limiter.check_and_record(f"patient:{normalized_email}")

    account = db.query(PatientAccount).filter(PatientAccount.email == normalized_email).first()
    if not account or not verify_password(payload.password, account.hashed_password):
        record_audit_event(
            db,
            actor_role="patient",
            actor_id=None,
            actor_email=normalized_email,
            action="patient_login",
            resource_type="patient_account",
            outcome="failed",
        )
        raise HTTPException(status_code=401, detail="Invalid patient email or password.")

    if account.is_demo and not is_demo_auth_enabled():
        raise HTTPException(status_code=403, detail="Demo accounts are disabled in production mode.")

    patient = db.query(Patient).filter(Patient.id == account.patient_id).first()
    record_audit_event(
        db,
        actor_role="patient",
        actor_id=account.id,
        actor_email=account.email,
        action="patient_login",
        resource_type="patient_account",
        resource_id=str(account.id),
    )

    token = create_access_token(
        subject_id=account.id,
        email=account.email,
        role="patient",
        patient_id=account.patient_id,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "patient",
        "account": {
            "id": account.id,
            "patient_id": account.patient_id,
            "patient_code": patient.patient_code if patient else "",
            "full_name": account.full_name,
            "email": account.email,
            "is_demo": account.is_demo,
        },
    }


@router.get("/dashboard")
def get_patient_dashboard(
    account: PatientAccount = Depends(get_current_patient_account),
    db: Session = Depends(get_db),
):
    """Return patient profile, family tree, doctor-reviewed assessments, clinical notes, and consents."""
    patient = db.query(Patient).filter(Patient.id == account.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Linked patient record not found.")

    family = (
        db.query(FamilyMember)
        .filter(FamilyMember.patient_id == patient.id)
        .order_by(FamilyMember.generation.asc(), FamilyMember.lineage.asc())
        .all()
    )
    assessments = (
        db.query(Assessment)
        .filter(Assessment.patient_id == patient.id)
        .order_by(desc(Assessment.created_at))
        .all()
    )
    notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == patient.id)
        .order_by(desc(ClinicalNote.created_at))
        .all()
    )
    uploads = (
        db.query(PatientReportUpload)
        .filter(
            PatientReportUpload.patient_id == patient.id,
            PatientReportUpload.file_type != "clinical_report",
        )
        .order_by(desc(PatientReportUpload.uploaded_at))
        .all()
    )
    doctors = db.query(Doctor).all()
    consent_map = {
        c.doctor_id: c
        for c in db.query(DoctorPatientConsent)
        .filter(DoctorPatientConsent.patient_id == patient.id)
        .all()
    }

    return {
        "patient": {
            "id": patient.id,
            "patient_code": patient.patient_code,
            "full_name": patient.full_name,
            "age": patient.age,
            "gender": patient.gender,
            "contact_phone": decrypt_field(patient.contact_phone),
            "contact_email": decrypt_field(patient.contact_email),
            "partner_name": patient.partner_name,
            "partner_age": patient.partner_age,
            "partner_gender": patient.partner_gender,
            "partner_medical_history": patient.partner_medical_history,
            "carrier_status": patient.carrier_status,
            "partner_carrier_status": patient.partner_carrier_status,
            "genetic_test_results": decrypt_field(patient.genetic_test_results),
            "unknown_genetic_status": patient.unknown_genetic_status,
            "family_history": patient.family_history,
            "primary_condition_interest": patient.primary_condition_interest,
            "assessment_status": patient.assessment_status,
        },
        "family_members": [FamilyMemberResponse.model_validate(m) for m in family],
        "assessments": [
            {
                "id": a.id,
                "condition_key": a.condition_key,
                "condition_name": a.condition_name,
                "inheritance_pattern": a.inheritance_pattern,
                "mother_genotype": a.mother_genotype,
                "father_genotype": a.father_genotype,
                "affected_probability": a.affected_probability,
                "carrier_probability": a.carrier_probability,
                "unaffected_non_carrier_probability": a.unaffected_non_carrier_probability,
                "status": a.status,
                "missing_information": a.missing_information,
                "result_summary": a.result_summary,
                "created_at": a.created_at.isoformat(),
            }
            for a in assessments
        ],
        "clinical_notes": [
            {
                "id": n.id,
                "doctor_id": n.doctor_id,
                "screening_stage": n.screening_stage,
                "review_status": n.review_status,
                "note_text": decrypt_field(n.note_text),
                "created_at": n.created_at.isoformat(),
            }
            for n in notes
        ],
        "uploaded_reports": [
            {
                "id": u.id,
                "title": u.title,
                "file_name": u.file_name,
                "file_type": u.file_type,
                "summary_text": decrypt_field(u.summary_text),
                "uploaded_at": u.uploaded_at.isoformat(),
            }
            for u in uploads
        ],
        "consents": [
            {
                "doctor_id": d.id,
                "doctor_name": d.full_name,
                "specialty": d.specialty,
                "clinic_name": d.clinic_name,
                "status": consent_map[d.id].status if d.id in consent_map else "not_linked",
                "updated_at": consent_map[d.id].updated_at.isoformat() if d.id in consent_map else None,
            }
            for d in doctors
        ],
    }


@router.put("/profile")
def update_patient_self_profile(
    payload: PatientProfileSelfUpdate,
    account: PatientAccount = Depends(get_current_patient_account),
    db: Session = Depends(get_db),
):
    """Allow patient to update personal/partner genetic intake details."""
    patient = db.query(Patient).filter(Patient.id == account.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient record not found.")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if k == "contact_phone" and v is not None:
            setattr(patient, k, encrypt_field(v))
        else:
            setattr(patient, k, v)
    db.commit()

    record_audit_event(
        db,
        actor_role="patient",
        actor_id=account.id,
        actor_email=account.email,
        action="patient_self_update",
        resource_type="patient",
        resource_id=str(patient.id),
    )
    return {"status": "updated", "patient_id": patient.id}


@router.post("/family", response_model=FamilyMemberResponse, status_code=201)
def add_patient_family_member(
    payload: FamilyMemberCreate,
    account: PatientAccount = Depends(get_current_patient_account),
    db: Session = Depends(get_db),
):
    """Allow patient to add a 3-generation family history member."""
    member = FamilyMember(patient_id=account.patient_id, **payload.model_dump())
    db.add(member)
    db.commit()
    db.refresh(member)
    record_audit_event(
        db,
        actor_role="patient",
        actor_id=account.id,
        actor_email=account.email,
        action="patient_add_family_member",
        resource_type="family_member",
        resource_id=str(member.id),
    )
    return member


@router.post("/consent")
def update_doctor_consent(
    payload: ConsentUpdateRequest,
    account: PatientAccount = Depends(get_current_patient_account),
    db: Session = Depends(get_db),
):
    """Grant or revoke consent for a specific doctor to access the patient's records."""
    doctor = db.query(Doctor).filter(Doctor.id == payload.doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")

    row = (
        db.query(DoctorPatientConsent)
        .filter(
            DoctorPatientConsent.patient_id == account.patient_id,
            DoctorPatientConsent.doctor_id == payload.doctor_id,
        )
        .first()
    )
    if row:
        row.status = payload.status
    else:
        row = DoctorPatientConsent(
            patient_id=account.patient_id,
            doctor_id=payload.doctor_id,
            status=payload.status,
        )
        db.add(row)
    db.commit()

    record_audit_event(
        db,
        actor_role="patient",
        actor_id=account.id,
        actor_email=account.email,
        action=f"consent_{payload.status}",
        resource_type="doctor_patient_consent",
        resource_id=f"patient:{account.patient_id}->doctor:{payload.doctor_id}",
    )
    return {"status": payload.status, "doctor_id": payload.doctor_id, "patient_id": account.patient_id}


@router.post("/reports/upload", status_code=201)
def upload_synthetic_report(
    payload: SyntheticUploadRequest,
    account: PatientAccount = Depends(get_current_patient_account),
    db: Session = Depends(get_db),
):
    """Safely validate and store an encrypted synthetic patient report summary."""
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", payload.file_name)
    if ".." in safe_name or safe_name.startswith("."):
        raise HTTPException(status_code=400, detail="Invalid file name.")

    upload = PatientReportUpload(
        patient_id=account.patient_id,
        title=payload.title.strip(),
        file_name=safe_name,
        file_type=payload.file_type,
        summary_text=encrypt_field(payload.summary_text.strip()),
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)

    record_audit_event(
        db,
        actor_role="patient",
        actor_id=account.id,
        actor_email=account.email,
        action="upload_synthetic_report",
        resource_type="patient_report_upload",
        resource_id=str(upload.id),
    )
    return {"id": upload.id, "title": upload.title, "file_name": upload.file_name}
