"""Patient management and dashboard statistics routes with consent & AES-256-GCM encryption."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from database.connection import get_db
from models.assessment import Assessment
from models.consent import DoctorPatientConsent
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from schemas.patient import PatientCreate, PatientResponse, PatientUpdate
from security.encryption import decrypt_field, encrypt_field
from services.audit_service import record_audit_event
from services.auth_service import get_current_doctor, verify_doctor_patient_consent

router = APIRouter(tags=["Patients & Dashboard"])


def _generate_patient_code(db: Session) -> str:
    last_patient = db.query(Patient).order_by(Patient.id.desc()).first()
    next_num = 1001 if not last_patient else 1001 + last_patient.id
    candidate = f"GB-{next_num}"
    while db.query(Patient).filter(Patient.patient_code == candidate).first():
        next_num += 1
        candidate = f"GB-{next_num}"
    return candidate


def _has_doctor_access(db: Session, doctor_id: int, patient_id: int) -> bool:
    direct = (
        db.query(DoctorPatientConsent)
        .filter(
            DoctorPatientConsent.patient_id == patient_id,
            DoctorPatientConsent.doctor_id == doctor_id,
        )
        .first()
    )
    if direct is not None:
        return direct.status == "granted"
    any_rows = (
        db.query(DoctorPatientConsent)
        .filter(DoctorPatientConsent.patient_id == patient_id)
        .count()
    )
    return any_rows == 0


def _serialize_patient(patient: Patient) -> PatientResponse:
    return PatientResponse(
        id=patient.id,
        patient_code=patient.patient_code,
        full_name=patient.full_name,
        age=patient.age,
        gender=patient.gender,
        contact_phone=decrypt_field(patient.contact_phone),
        contact_email=decrypt_field(patient.contact_email),
        address=decrypt_field(patient.address),
        partner_name=patient.partner_name,
        partner_age=patient.partner_age,
        partner_gender=patient.partner_gender,
        partner_medical_history=patient.partner_medical_history,
        known_genetic_conditions=patient.known_genetic_conditions,
        carrier_status=patient.carrier_status,
        partner_carrier_status=patient.partner_carrier_status,
        genetic_test_results=decrypt_field(patient.genetic_test_results),
        unknown_genetic_status=patient.unknown_genetic_status,
        family_history=patient.family_history,
        primary_condition_interest=patient.primary_condition_interest,
        assessment_status=patient.assessment_status,
        created_by_doctor_id=patient.created_by_doctor_id,
        created_at=patient.created_at,
        updated_at=patient.updated_at,
    )


@router.get("/api/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Return live dashboard KPIs, charts, recent patients, and recent activity filtered by consent."""
    all_patients = db.query(Patient).order_by(desc(Patient.updated_at)).all()
    patients = [p for p in all_patients if _has_doctor_access(db, current_doctor.id, p.id)]
    allowed_ids = {p.id for p in patients}

    assessments = [
        a
        for a in db.query(Assessment).order_by(desc(Assessment.created_at)).all()
        if a.patient_id in allowed_ids
    ]

    total_patients = len(patients)
    total_assessments = len(assessments)
    cases_requiring_review = sum(
        1 for p in patients if p.assessment_status in ("Requires Review", "Pending Testing")
    )
    recent_assessments_count = sum(1 for a in assessments if a.status == "Completed")

    status_counts = {}
    for p in patients:
        key = p.assessment_status or "Requires Review"
        status_counts[key] = status_counts.get(key, 0) + 1

    condition_counts = {}
    for a in assessments:
        condition_counts[a.condition_name] = condition_counts.get(a.condition_name, 0) + 1

    recent_activity = []
    patient_lookup = {p.id: p for p in patients}
    for a in assessments[:6]:
        patient_obj = patient_lookup.get(a.patient_id)
        recent_activity.append(
            {
                "id": f"assess-{a.id}",
                "type": "assessment",
                "title": f"{a.condition_name} assessment — {patient_obj.full_name if patient_obj else 'Patient'}",
                "status": a.status,
                "timestamp": a.created_at.isoformat(),
                "detail": a.result_summary[:110] + ("..." if len(a.result_summary) > 110 else ""),
            }
        )

    return {
        "total_patients": total_patients,
        "total_assessments": total_assessments,
        "cases_requiring_review": cases_requiring_review,
        "recent_assessments_count": recent_assessments_count,
        "status_breakdown": [{"label": k, "count": v} for k, v in status_counts.items()],
        "condition_breakdown": [{"label": k, "count": v} for k, v in condition_counts.items()],
        "recent_patients": [_serialize_patient(p) for p in patients[:6]],
        "recent_activity": recent_activity,
    }


@router.get("/api/patients", response_model=List[PatientResponse])
def list_patients(
    q: Optional[str] = Query(None, description="Search by name, patient code, or partner"),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """List consented patients with optional search and assessment status filter."""
    query = db.query(Patient)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Patient.full_name.ilike(pattern),
                Patient.patient_code.ilike(pattern),
                Patient.partner_name.ilike(pattern),
                Patient.known_genetic_conditions.ilike(pattern),
            )
        )
    if status_filter and status_filter != "All":
        query = query.filter(Patient.assessment_status == status_filter)
    rows = query.order_by(desc(Patient.updated_at)).all()
    return [_serialize_patient(p) for p in rows if _has_doctor_access(db, current_doctor.id, p.id)]


@router.post("/api/patients", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Create a new patient record (with AES-256-GCM encrypted sensitive fields) & grant creator consent."""
    code = (payload.patient_code or "").strip() or _generate_patient_code(db)
    if db.query(Patient).filter(Patient.patient_code == code).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Patient ID '{code}' already exists.",
        )

    data = payload.model_dump()
    data["patient_code"] = code
    data["contact_phone"] = encrypt_field(data.get("contact_phone"))
    data["contact_email"] = encrypt_field(data.get("contact_email"))
    data["address"] = encrypt_field(data.get("address"))
    data["genetic_test_results"] = encrypt_field(data.get("genetic_test_results"))

    patient = Patient(**data, created_by_doctor_id=current_doctor.id)
    db.add(patient)
    db.flush()

    db.add(
        DoctorPatientConsent(
            patient_id=patient.id,
            doctor_id=current_doctor.id,
            status="granted",
        )
    )

    def _map_status(raw: Optional[str]) -> str:
        val = (raw or "unknown").lower()
        if val in ("affected", "aa"):
            return "affected"
        if val in ("carrier", "confirmed_carrier", "aa_carrier", "heterozygous"):
            return "confirmed_carrier"
        if val in ("non_carrier", "no_known_condition"):
            return "no_known_condition"
        return "unknown"

    db.add(
        FamilyMember(
            patient_id=patient.id,
            name=patient.full_name,
            relationship_type="Patient",
            lineage="patient",
            generation=3,
            known_condition=patient.known_genetic_conditions or "None reported",
            genetic_status=_map_status(patient.carrier_status),
            notes="Primary patient intake record.",
        )
    )
    if patient.partner_name:
        db.add(
            FamilyMember(
                patient_id=patient.id,
                name=patient.partner_name,
                relationship_type="Partner",
                lineage="partner",
                generation=3,
                known_condition=patient.known_genetic_conditions or "None reported",
                genetic_status=_map_status(patient.partner_carrier_status),
                notes=patient.partner_medical_history or "Partner intake record.",
            )
        )

    db.commit()
    db.refresh(patient)

    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="create_patient",
        resource_type="patient",
        resource_id=str(patient.id),
    )
    return _serialize_patient(patient)


@router.get("/api/patients/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Fetch a single consented patient profile."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="view_patient",
        resource_type="patient",
        resource_id=str(patient_id),
    )
    return _serialize_patient(patient)


@router.put("/api/patients/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: int,
    payload: PatientUpdate,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Update an existing consented patient and partner record."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    encrypted_cols = {"contact_phone", "contact_email", "address", "genetic_test_results"}
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field in encrypted_cols and value is not None:
            setattr(patient, field, encrypt_field(value))
        else:
            setattr(patient, field, value)

    db.commit()
    db.refresh(patient)
    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="update_patient",
        resource_type="patient",
        resource_id=str(patient_id),
    )
    return _serialize_patient(patient)


@router.delete("/api/patients/{patient_id}", status_code=status.HTTP_200_OK)
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Delete a consented patient record along with cascaded family history and assessments."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    db.delete(patient)
    db.commit()
    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="delete_patient",
        resource_type="patient",
        resource_id=str(patient_id),
    )
    return {"status": "deleted", "patient_id": patient_id}
