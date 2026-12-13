"""Machine-learning experimental ranking and evaluation routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ml.predictor import get_ml_evaluation_metrics, predict_condition_ranking
from services.auth_service import get_current_doctor

router = APIRouter(prefix="/api/ml", tags=["Experimental ML"])


class MLTriageRequest(BaseModel):
    mother_status: str = "unknown"
    father_status: str = "unknown"
    maternal_family_history: int = 0
    paternal_family_history: int = 0


@router.get("/metrics")
def ml_metrics(current_user=Depends(get_current_doctor)):
    """Return Logistic Regression vs. Random Forest vs. rule-baseline evaluation metrics."""
    return get_ml_evaluation_metrics()


@router.post("/triage")
def ml_triage(payload: MLTriageRequest, current_user=Depends(get_current_doctor)):
    """Return experimental ML condition-ranking (never overrides Mendelian calculations)."""
    return predict_condition_ranking(
        mother_status=payload.mother_status,
        father_status=payload.father_status,
        maternal_family_history=payload.maternal_family_history,
        paternal_family_history=payload.paternal_family_history,
    )
