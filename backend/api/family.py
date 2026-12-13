"""Three-generation ancestral family tree routes with consent enforcement."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.connection import get_db
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from schemas.family import FamilyMemberCreate, FamilyMemberResponse, FamilyMemberUpdate
from services.audit_service import record_audit_event
from services.auth_service import get_current_doctor, verify_doctor_patient_consent

router = APIRouter(prefix="/api/patients", tags=["Family Genetic Tree"])


@router.get("/{patient_id}/family", response_model=List[FamilyMemberResponse])
def get_patient_family(
    patient_id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Return all family members across 3 generations for a consented patient."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    return (
        db.query(FamilyMember)
        .filter(FamilyMember.patient_id == patient_id)
        .order_by(FamilyMember.generation.asc(), FamilyMember.lineage.asc(), FamilyMember.id.asc())
        .all()
    )


@router.post(
    "/{patient_id}/family",
    response_model=FamilyMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_family_member(
    patient_id: int,
    payload: FamilyMemberCreate,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Add a family member node to the patient's three-generation pedigree."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    member = FamilyMember(patient_id=patient_id, **payload.model_dump())
    db.add(member)
    db.commit()
    db.refresh(member)
    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="add_family_member",
        resource_type="family_member",
        resource_id=str(member.id),
    )
    return member


@router.put("/{patient_id}/family/{member_id}", response_model=FamilyMemberResponse)
def update_family_member(
    patient_id: int,
    member_id: int,
    payload: FamilyMemberUpdate,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Edit an existing family member's condition or genetic status."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    member = (
        db.query(FamilyMember)
        .filter(FamilyMember.id == member_id, FamilyMember.patient_id == patient_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Family member not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, field, value)

    db.commit()
    db.refresh(member)
    return member


@router.delete("/{patient_id}/family/{member_id}")
def delete_family_member(
    patient_id: int,
    member_id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Delete a family member node."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    member = (
        db.query(FamilyMember)
        .filter(FamilyMember.id == member_id, FamilyMember.patient_id == patient_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Family member not found.")

    db.delete(member)
    db.commit()
    return {"status": "deleted", "member_id": member_id}
