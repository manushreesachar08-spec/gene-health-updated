"""Assessment PDF report generation routes (Doctor with consent or Patient own report)."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import desc
from sqlalchemy.orm import Session

from database.connection import get_db
from genetic_engine.inheritance import calculate_genetic_risk
from models.assessment import Assessment
from models.clinical_note import ClinicalNote
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from models.patient_report import PatientReportUpload
from schemas.genetics import ReportGenerateRequest
from security.encryption import decrypt_field, encrypt_field
from services.audit_service import record_audit_event
from services.auth_service import get_current_actor, verify_doctor_patient_consent
from services.report_service import (
    build_clinical_report_data,
    generate_assessment_pdf,
    resolve_parental_statuses,
)

router = APIRouter(prefix="/api/reports", tags=["Assessment Reports"])


@router.post("/generate")
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    actor: Dict[str, Any] = Depends(get_current_actor),
):
    """Generate and stream a downloadable ReportLab PDF assessment report."""
    if actor["role"] == "patient":
        if actor["patient_id"] != payload.patient_id:
            raise HTTPException(status_code=403, detail="Patients can only download their own reports.")
        doctor = None
    else:
        verify_doctor_patient_consent(db, actor["id"], payload.patient_id)
        doctor = db.query(Doctor).filter(Doctor.id == actor["id"]).first()

    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    # Decrypt sensitive patient contact/results fields in memory for PDF rendering
    original_phone = patient.contact_phone
    patient.contact_phone = decrypt_field(original_phone)

    family_members = (
        db.query(FamilyMember)
        .filter(FamilyMember.patient_id == patient.id)
        .order_by(FamilyMember.generation.asc(), FamilyMember.lineage.asc())
        .all()
    )

    assessment = None
    if payload.assessment_id is not None:
        assessment = (
            db.query(Assessment)
            .filter(Assessment.id == payload.assessment_id, Assessment.patient_id == patient.id)
            .first()
        )
        if not assessment:
            raise HTTPException(status_code=404, detail="Assessment not found for this patient.")
    else:
        assessment = (
            db.query(Assessment)
            .filter(Assessment.patient_id == patient.id)
            .order_by(desc(Assessment.created_at))
            .first()
        )

    notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == patient.id)
        .order_by(desc(ClinicalNote.created_at))
        .all()
    )

    pdf_bytes = generate_assessment_pdf(
        patient=patient,
        family_members=family_members,
        assessment=assessment,
        doctor=doctor,
        notes=notes,
    )
    patient.contact_phone = original_phone

    record_audit_event(
        db,
        actor_role=actor["role"],
        actor_id=actor["id"],
        actor_email=actor["email"],
        action="generate_pdf_report",
        resource_type="patient",
        resource_id=str(patient.id),
    )

    filename = f"GeneBridge_Assessment_{patient.patient_code}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _authorize_patient_report_access(
    db: Session, actor: Dict[str, Any], patient_id: int
) -> Optional[Doctor]:
    if actor["role"] == "patient":
        if actor["patient_id"] != patient_id:
            raise HTTPException(status_code=403, detail="Patients can only access their own reports.")
        return None
    verify_doctor_patient_consent(db, actor["id"], patient_id)
    return db.query(Doctor).filter(Doctor.id == actor["id"]).first()


@router.post("/clinical")
def generate_clinical_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    actor: Dict[str, Any] = Depends(get_current_actor),
):
    """Fetch latest patient data, run Mendelian analysis if needed, save report in SQLite, and return JSON."""
    doctor = _authorize_patient_report_access(db, actor, payload.patient_id)
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    family_members = (
        db.query(FamilyMember)
        .filter(FamilyMember.patient_id == patient.id)
        .order_by(FamilyMember.generation.asc(), FamilyMember.lineage.asc())
        .all()
    )
    notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == patient.id)
        .order_by(desc(ClinicalNote.created_at))
        .all()
    )

    assessment = None
    if payload.assessment_id is not None:
        assessment = (
            db.query(Assessment)
            .filter(Assessment.id == payload.assessment_id, Assessment.patient_id == patient.id)
            .first()
        )
        if not assessment:
            raise HTTPException(status_code=404, detail="Assessment not found for this patient.")
    else:
        assessment = (
            db.query(Assessment)
            .filter(Assessment.patient_id == patient.id)
            .order_by(desc(Assessment.created_at))
            .first()
        )

    # If no saved assessment exists yet, run Mendelian Genetic Engine on stored patient/partner data & save it
    if assessment is None:
        resolved = resolve_parental_statuses(patient)
        result = calculate_genetic_risk(
            condition_key=resolved["condition_key"],
            mother_status=resolved["mother_status"],
            father_status=resolved["father_status"],
        )
        status_label = (
            "Completed"
            if result["calculation_status"] == "completed"
            else "Future Model (Not Calculated)"
            if result["calculation_status"] == "unsupported_future_model"
            else "Requires Review"
        )
        assessment = Assessment(
            patient_id=patient.id,
            doctor_id=doctor.id if doctor else patient.created_by_doctor_id,
            condition_key=result["condition_key"],
            condition_name=result["condition_name"],
            inheritance_pattern=result["inheritance_pattern"],
            mother_status=result["mother_status_label"],
            father_status=result["father_status_label"],
            mother_genotype=result["mother_genotype"],
            father_genotype=result["father_genotype"],
            affected_probability=result["affected_probability"],
            carrier_probability=result["carrier_probability"],
            unaffected_non_carrier_probability=result["unaffected_non_carrier_probability"],
            status=status_label,
            missing_information="; ".join(result["missing_information"]),
            result_summary=result["clinical_summary"],
            punnett_json=json.dumps(result["punnett_square"]),
            screening_options_json=json.dumps(result["screening_options"]),
            assumptions_limitations_json=json.dumps(result["assumptions_and_limitations"]),
        )
        db.add(assessment)
        if result["calculation_status"] == "completed":
            patient.assessment_status = "Completed"
        elif result["calculation_status"] == "insufficient_information":
            patient.assessment_status = "Requires Review"
        db.commit()
        db.refresh(assessment)

    report_data = build_clinical_report_data(
        patient=patient,
        family_members=family_members,
        assessment=assessment,
        doctor=doctor,
        notes=notes,
    )

    condition_name = report_data["genetic_findings_and_carrier_status"]["condition_name"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    saved_report = PatientReportUpload(
        patient_id=patient.id,
        title=f"Clinical Report — {condition_name}",
        file_name=f"GenHealth_Report_{patient.patient_code}_{stamp}.pdf",
        file_type="clinical_report",
        summary_text=encrypt_field(json.dumps(report_data)),
    )
    db.add(saved_report)
    db.commit()
    db.refresh(saved_report)

    record_audit_event(
        db,
        actor_role=actor["role"],
        actor_id=actor["id"],
        actor_email=actor["email"],
        action="generate_clinical_report",
        resource_type="patient",
        resource_id=str(patient.id),
        detail=f"report_id:{saved_report.id}",
    )

    return {
        "report_id": saved_report.id,
        "patient_id": patient.id,
        "title": saved_report.title,
        "file_name": saved_report.file_name,
        "created_at": saved_report.uploaded_at.isoformat() if saved_report.uploaded_at else None,
        "report": report_data,
    }


@router.get("/history/{patient_id}")
def get_report_history(
    patient_id: int,
    db: Session = Depends(get_db),
    actor: Dict[str, Any] = Depends(get_current_actor),
):
    """Return previously generated clinical reports for a consented patient."""
    _authorize_patient_report_access(db, actor, patient_id)
    rows = (
        db.query(PatientReportUpload)
        .filter(
            PatientReportUpload.patient_id == patient_id,
            PatientReportUpload.file_type == "clinical_report",
        )
        .order_by(desc(PatientReportUpload.uploaded_at))
        .all()
    )
    history = []
    for row in rows:
        raw_json = decrypt_field(row.summary_text)
        try:
            parsed = json.loads(raw_json) if raw_json else {}
        except json.JSONDecodeError:
            parsed = {}
        history.append(
            {
                "report_id": row.id,
                "patient_id": row.patient_id,
                "title": row.title,
                "file_name": row.file_name,
                "created_at": row.uploaded_at.isoformat() if row.uploaded_at else None,
                "report": parsed,
            }
        )
    return history


@router.get("/{report_id}/pdf")
def download_saved_report_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    actor: Dict[str, Any] = Depends(get_current_actor),
):
    """Download a ReportLab PDF for a previously generated clinical report."""
    saved = (
        db.query(PatientReportUpload)
        .filter(
            PatientReportUpload.id == report_id,
            PatientReportUpload.file_type == "clinical_report",
        )
        .first()
    )
    if not saved:
        raise HTTPException(status_code=404, detail="Saved clinical report not found.")

    doctor = _authorize_patient_report_access(db, actor, saved.patient_id)
    patient = db.query(Patient).filter(Patient.id == saved.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    family_members = (
        db.query(FamilyMember)
        .filter(FamilyMember.patient_id == patient.id)
        .order_by(FamilyMember.generation.asc(), FamilyMember.lineage.asc())
        .all()
    )
    notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == patient.id)
        .order_by(desc(ClinicalNote.created_at))
        .all()
    )
    assessment = (
        db.query(Assessment)
        .filter(Assessment.patient_id == patient.id)
        .order_by(desc(Assessment.created_at))
        .first()
    )

    pdf_bytes = generate_assessment_pdf(
        patient=patient,
        family_members=family_members,
        assessment=assessment,
        doctor=doctor,
        notes=notes,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{saved.file_name}"'},
    )
