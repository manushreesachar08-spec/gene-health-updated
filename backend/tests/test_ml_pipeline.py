"""Tests for Phase 6 ML training, leakage prevention, and non-override behavior."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from genetic_engine.inheritance import calculate_genetic_risk
from ml.predictor import get_ml_evaluation_metrics, predict_condition_ranking


def test_ml_metrics_exist_and_zero_leakage():
    metrics = get_ml_evaluation_metrics()
    assert metrics["available"] is True
    assert metrics["dataset_summary"]["scenario_group_overlap"] == 0
    assert "logistic_regression" in metrics["models"]
    assert "random_forest" in metrics["models"]
    assert "rule_based_baseline" in metrics["models"]
    assert 0.0 <= metrics["models"]["random_forest"]["accuracy"] <= 1.0


def test_ml_triage_does_not_override_mendelian_engine():
    triage = predict_condition_ranking("carrier", "unknown", maternal_family_history=1)
    assert triage["available"] is True
    assert len(triage["rankings"]) == 6
    assert "never" in triage["disclaimer"].lower() or "not" in triage["disclaimer"].lower()

    # Mendelian engine still strictly enforces insufficient_information on unknown
    engine_res = calculate_genetic_risk("beta_thalassemia", "carrier", "unknown")
    assert engine_res["calculation_status"] == "insufficient_information"
    assert engine_res["affected_probability"] is None
