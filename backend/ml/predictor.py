"""Phase 6: Read-only ML inference & experimental condition-ranking service."""

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd

from genetic_engine.inheritance import CONDITION_CATALOG

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
METRICS_PATH = ARTIFACTS_DIR / "evaluation_metrics.json"
RF_MODEL_PATH = ARTIFACTS_DIR / "random_forest.joblib"
LR_MODEL_PATH = ARTIFACTS_DIR / "logistic_regression.joblib"

_MODELS_CACHE: Dict[str, Any] = {}


def _load_models():
    if "rf" not in _MODELS_CACHE and RF_MODEL_PATH.exists():
        _MODELS_CACHE["rf"] = joblib.load(RF_MODEL_PATH)
    if "lr" not in _MODELS_CACHE and LR_MODEL_PATH.exists():
        _MODELS_CACHE["lr"] = joblib.load(LR_MODEL_PATH)


def get_ml_evaluation_metrics() -> Dict[str, Any]:
    if not METRICS_PATH.exists():
        return {"available": False, "detail": "ML artifacts not trained yet."}
    data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    data["available"] = True
    return data


def predict_condition_ranking(
    mother_status: str,
    father_status: str,
    maternal_family_history: int = 0,
    paternal_family_history: int = 0,
) -> Dict[str, Any]:
    """Rank conditions experimentally using Random Forest & Logistic Regression.

    NEVER overrides Mendelian inheritance rules; clearly tagged experimental.
    """
    _load_models()
    rf_model = _MODELS_CACHE.get("rf")
    lr_model = _MODELS_CACHE.get("lr")

    if rf_model is None or lr_model is None:
        return {
            "available": False,
            "rankings": [],
            "disclaimer": "ML models not loaded.",
        }

    m_norm = (mother_status or "unknown").lower()
    f_norm = (father_status or "unknown").lower()
    unknown_flag = int(m_norm == "unknown" or f_norm == "unknown")
    missing_cnt = int(m_norm == "unknown") + int(f_norm == "unknown")

    rows = []
    cond_list = list(CONDITION_CATALOG.values())
    for cond in cond_list:
        rows.append(
            {
                "condition_key": cond["condition_key"],
                "inheritance_pattern": cond["inheritance_pattern"],
                "mother_status": m_norm,
                "father_status": f_norm,
                "mother_confirmed_carrier": int(m_norm == "carrier"),
                "father_confirmed_carrier": int(f_norm == "carrier"),
                "mother_affected": int(m_norm == "affected"),
                "father_affected": int(f_norm == "affected"),
                "unknown_status_flag": unknown_flag,
                "missing_info_count": missing_cnt,
                "maternal_family_history": int(bool(maternal_family_history)),
                "paternal_family_history": int(bool(paternal_family_history)),
            }
        )

    df = pd.DataFrame(rows)
    rf_probs = rf_model.predict_proba(df)
    rf_classes = list(rf_model.classes_)
    rf_preds = rf_model.predict(df)
    lr_preds = lr_model.predict(df)

    high_idx = rf_classes.index("High_Risk") if "High_Risk" in rf_classes else 0
    carrier_idx = rf_classes.index("Carrier_Risk") if "Carrier_Risk" in rf_classes else 0

    rankings: List[Dict[str, Any]] = []
    for i, cond in enumerate(cond_list):
        priority_score = round(float(rf_probs[i][high_idx] + 0.5 * rf_probs[i][carrier_idx]), 4)
        rankings.append(
            {
                "condition_key": cond["condition_key"],
                "condition_name": cond["condition_name"],
                "inheritance_pattern": cond["inheritance_pattern"],
                "rf_predicted_tier": str(rf_preds[i]),
                "lr_predicted_tier": str(lr_preds[i]),
                "experimental_priority_score": priority_score,
            }
        )

    rankings.sort(key=lambda x: x["experimental_priority_score"], reverse=True)
    return {
        "available": True,
        "rankings": rankings,
        "disclaimer": (
            "Experimental ML condition-ranking evaluated on synthetic data only. "
            "Does NOT replace or override validated Mendelian inheritance calculations."
        ),
    }
