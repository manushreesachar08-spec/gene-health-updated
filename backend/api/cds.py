"""Phase 7: Clinical Decision Support (CDS) & Clinician Notes routes."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from database.connection import get_db
from genetic_engine.inheritance import calculate_genetic_risk
from ml.predictor import predict_condition_ranking
from models.assessment import Assessment
from models.clinical_note import ClinicalNote
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from rag.retriever import retrieve_evidence
from security.encryption import decrypt_field, encrypt_field
from services.audit_service import record_audit_event
from services.auth_service import get_current_doctor, verify_doctor_patient_consent

router = APIRouter(prefix="/api/cds", tags=["Clinical Decision Support"])


class ClinicalNoteCreate(BaseModel):
    screening_stage: str = Field(
        "pre_conception_carrier_screening",
        pattern="^(pre_conception_carrier_screening|prenatal_screening|prenatal_diagnostic_testing|general_counseling)$",
    )
    review_status: str = Field(
        "Clinician Reviewed",
        pattern="^(Pending Review|Clinician Reviewed|Follow-up Recommended)$",
    )
    note_text: str = Field(..., min_length=3, max_length=4000)


@router.get("/patient/{patient_id}")
def get_clinical_decision_support(
    patient_id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Aggregate Mendelian engine, experimental ML ranking, RAG evidence, and screening stages."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    family = db.query(FamilyMember).filter(FamilyMember.patient_id == patient_id).all()
    latest_assessment = (
        db.query(Assessment)
        .filter(Assessment.patient_id == patient_id)
        .order_by(desc(Assessment.created_at))
        .first()
    )

    mendelian = calculate_genetic_risk(
        condition_key=patient.primary_condition_interest or "beta_thalassemia",
        mother_status=patient.carrier_status or "unknown",
        father_status=patient.partner_carrier_status or "unknown",
    )

    maternal_fh = int(any(m.lineage == "maternal" and m.genetic_status in ("affected", "confirmed_carrier") for m in family))
    paternal_fh = int(any(m.lineage == "paternal" and m.genetic_status in ("affected", "confirmed_carrier") for m in family))

    ml_ranking = predict_condition_ranking(
        mother_status=patient.carrier_status or "unknown",
        father_status=patient.partner_carrier_status or "unknown",
        maternal_family_history=maternal_fh,
        paternal_family_history=paternal_fh,
    )

    rag_evidence = retrieve_evidence(
        question=f"pre-conception carrier screening vs prenatal diagnostic testing {mendelian['condition_name']}",
        patient_condition=mendelian["condition_key"],
        top_k=3,
    )

    notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == patient_id)
        .order_by(desc(ClinicalNote.created_at))
        .all()
    )

    screening_taxonomy = {
        "pre_conception_carrier_screening": [
            opt for opt in mendelian["screening_options"] if "pre-conception" in opt.lower() or "carrier" in opt.lower()
        ]
        or ["Offer pre-conception carrier screening for both biological partners prior to pregnancy."],
        "prenatal_screening": [
            "Non-invasive prenatal risk assessment (e.g., cell-free DNA fetal sex when indicated for X-linked risk or ultrasound monitoring) estimates risk without establishing definitive fetal genotype."
        ],
        "prenatal_diagnostic_testing": [
            "Chorionic villus sampling (CVS) or amniocentesis with targeted molecular analysis confirms fetal genotype during pregnancy when parental variants are characterized."
        ],
    }

    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="view_cds_summary",
        resource_type="patient",
        resource_id=str(patient_id),
    )

    return {
        "patient_id": patient.id,
        "patient_code": patient.patient_code,
        "mendelian_assessment": mendelian,
        "latest_saved_assessment_id": latest_assessment.id if latest_assessment else None,
        "experimental_ml_ranking": ml_ranking,
        "rag_evidence_chunks": rag_evidence["chunks"],
        "screening_taxonomy": screening_taxonomy,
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
        "clinician_review_notice": (
            "Educational decision-support prototype. Do not automatically order tests or issue "
            "definitive diagnoses. All screening considerations require qualified clinician review."
        ),
    }


@router.post("/patient/{patient_id}/notes", status_code=201)
def add_clinical_note(
    patient_id: int,
    payload: ClinicalNoteCreate,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Save an encrypted clinician review note and update assessment review status."""
    verify_doctor_patient_consent(db, current_doctor.id, patient_id)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    note = ClinicalNote(
        patient_id=patient_id,
        doctor_id=current_doctor.id,
        screening_stage=payload.screening_stage,
        review_status=payload.review_status,
        note_text=encrypt_field(payload.note_text.strip()),
    )
    db.add(note)
    if payload.review_status == "Clinician Reviewed":
        patient.assessment_status = "Completed"
    elif payload.review_status == "Follow-up Recommended":
        patient.assessment_status = "Requires Review"
    db.commit()
    db.refresh(note)

    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="create_clinical_note",
        resource_type="clinical_note",
        resource_id=str(note.id),
        detail=f"patient:{patient_id} stage:{payload.screening_stage}",
    )

    return {
        "id": note.id,
        "patient_id": note.patient_id,
        "doctor_id": note.doctor_id,
        "screening_stage": note.screening_stage,
        "review_status": note.review_status,
        "note_text": decrypt_field(note.note_text),
        "created_at": note.created_at.isoformat(),
    }
