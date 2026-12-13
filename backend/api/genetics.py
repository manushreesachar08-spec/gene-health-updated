"""Genetic risk calculation and ChromaDB RAG clinical assistant routes."""

import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from database.connection import get_db
from genetic_engine.inheritance import calculate_genetic_risk, list_supported_conditions
from models.assessment import Assessment
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from schemas.genetics import (
    AssessmentSummaryResponse,
    AssistantQueryRequest,
    AssistantQueryResponse,
    GeneticCalculationRequest,
    GeneticCalculationResponse,
)
from security.guardrails import sanitize_medical_output, verify_citations
from services.assistant_service import CURATED_MEDICAL_REFERENCES, RAGClinicalAssistant
from services.audit_service import record_audit_event
from services.auth_service import (
    get_current_actor,
    get_current_doctor,
    verify_doctor_patient_consent,
)

router = APIRouter(tags=["Genetic Risk Engine & Assistant"])
assistant_service = RAGClinicalAssistant()


@router.get("/api/genetics/conditions")
def get_conditions(actor: Dict[str, Any] = Depends(get_current_actor)):
    """Return all supported hereditary conditions across AR, AD, and X-Linked models."""
    return {"conditions": list_supported_conditions()}


@router.post("/api/genetics/calculate", response_model=GeneticCalculationResponse)
def run_genetic_calculation(
    payload: GeneticCalculationRequest,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Run the deterministic Python Mendelian inheritance engine and optionally save to SQLite."""
    patient = None
    if payload.patient_id is not None:
        verify_doctor_patient_consent(db, current_doctor.id, payload.patient_id)
        patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found.")

    try:
        result = calculate_genetic_risk(
            condition_key=payload.condition_key,
            mother_status=payload.mother_status,
            father_status=payload.father_status,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    assessment_id: Optional[int] = None
    if payload.save_assessment and patient is not None:
        if result["calculation_status"] == "completed":
            status_label = "Completed"
        elif result["calculation_status"] == "unsupported_future_model":
            status_label = "Future Model (Not Calculated)"
        else:
            status_label = "Requires Review"

        assessment = Assessment(
            patient_id=patient.id,
            doctor_id=current_doctor.id,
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
        assessment_id = assessment.id

    record_audit_event(
        db,
        actor_role="doctor",
        actor_id=current_doctor.id,
        actor_email=current_doctor.email,
        action="calculate_genetic_risk",
        resource_type="assessment",
        resource_id=str(assessment_id or "unsaved"),
        detail=f"condition:{payload.condition_key} status:{result['calculation_status']}",
    )

    result["assessment_id"] = assessment_id
    result["patient_id"] = payload.patient_id
    return result


@router.get("/api/genetics/assessments", response_model=List[AssessmentSummaryResponse])
def list_assessments(
    patient_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """List saved genetic risk assessments for consented patients."""
    query = db.query(Assessment)
    if patient_id is not None:
        verify_doctor_patient_consent(db, current_doctor.id, patient_id)
        query = query.filter(Assessment.patient_id == patient_id)
    return query.order_by(desc(Assessment.created_at)).all()


@router.get("/api/assistant/references")
def get_assistant_references(actor: Dict[str, Any] = Depends(get_current_actor)):
    """Return verified public medical references for the AI assistant sidebar."""
    return {
        "references": CURATED_MEDICAL_REFERENCES,
        "is_demo_mode": False,
        "rag_backend": "ChromaDB Semantic Retrieval (all-MiniLM-L6-v2)",
    }


@router.post("/api/assistant/query", response_model=AssistantQueryResponse)
def query_assistant(
    payload: AssistantQueryRequest,
    db: Session = Depends(get_db),
    actor: Dict[str, Any] = Depends(get_current_actor),
):
    """Evidence-based RAG clinical assistant endpoint with PII stripping and citation guardrails."""
    patient = None
    family_members = []
    latest_assessment = None

    effective_patient_id = payload.patient_id
    if actor["role"] == "patient":
        effective_patient_id = actor["patient_id"]
    elif effective_patient_id is not None:
        verify_doctor_patient_consent(db, actor["id"], effective_patient_id)

    if effective_patient_id is not None:
        patient = db.query(Patient).filter(Patient.id == effective_patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found.")
        family_members = (
            db.query(FamilyMember).filter(FamilyMember.patient_id == patient.id).all()
        )
        latest_assessment = (
            db.query(Assessment)
            .filter(Assessment.patient_id == patient.id)
            .order_by(desc(Assessment.created_at))
            .first()
        )

    res = assistant_service.answer_question(
        question=payload.question,
        patient=patient,
        family_members=family_members,
        latest_assessment=latest_assessment,
    )
    res["answer"] = sanitize_medical_output(res["answer"])
    res["citations"] = verify_citations(res["citations"])

    record_audit_event(
        db,
        actor_role=actor["role"],
        actor_id=actor["id"],
        actor_email=actor["email"],
        action="rag_assistant_query",
        resource_type="assistant",
        resource_id=str(effective_patient_id or "general"),
    )
    return res
