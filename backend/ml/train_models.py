"""Phase 6: Train and evaluate Logistic Regression and Random Forest on Dataset B.

Uses grouped train/test splits (`synthetic_train.csv` vs. `synthetic_test.csv`)
and 5-fold GroupKFold cross-validation so identical genetic scenario groups never
leak across splits. Compares ML models against a deterministic rule-based baseline.

IMPORTANT: Synthetic labels are derived from deterministic Mendelian inheritance rules;
ML metrics measure reproduction of simulated rules on synthetic scenarios rather than
real-world clinical diagnostic accuracy. ML predictions NEVER override Mendelian rules.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
TRAIN_PATH = ROOT_DIR / "data" / "synthetic" / "synthetic_train.csv"
TEST_PATH = ROOT_DIR / "data" / "synthetic" / "synthetic_test.csv"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
EVAL_REPORT_PATH = ROOT_DIR / "docs" / "ML_EVALUATION_REPORT.md"

CATEGORICAL_FEATURES = [
    "condition_key",
    "inheritance_pattern",
    "mother_status",
    "father_status",
]
NUMERIC_FEATURES = [
    "mother_confirmed_carrier",
    "father_confirmed_carrier",
    "mother_affected",
    "father_affected",
    "unknown_status_flag",
    "missing_info_count",
    "maternal_family_history",
    "paternal_family_history",
]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
TARGET_COLUMN = "simulated_risk_tier"
CLASS_ORDER = ["High_Risk", "Carrier_Risk", "Low_Risk", "Insufficient_Info"]


def _rule_based_baseline_predict(df: pd.DataFrame) -> List[str]:
    """Simple heuristic family-history + missingness rule baseline (non-Mendelian)."""
    preds: List[str] = []
    for _, row in df.iterrows():
        if int(row["unknown_status_flag"]) == 1:
            preds.append("Insufficient_Info")
        elif int(row["mother_affected"]) == 1 or int(row["father_affected"]) == 1:
            preds.append("High_Risk")
        elif int(row["mother_confirmed_carrier"]) == 1 and int(row["father_confirmed_carrier"]) == 1:
            preds.append("High_Risk")
        elif int(row["mother_confirmed_carrier"]) == 1 or int(row["father_confirmed_carrier"]) == 1:
            preds.append("Carrier_Risk")
        else:
            preds.append("Low_Risk")
    return preds


def _evaluate_predictions(y_true: pd.Series, y_pred: Any) -> Dict[str, Any]:
    cm = confusion_matrix(y_true, y_pred, labels=CLASS_ORDER).tolist()
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "confusion_matrix_labels": CLASS_ORDER,
        "confusion_matrix": cm,
        "per_class": classification_report(
            y_true, y_pred, labels=CLASS_ORDER, output_dict=True, zero_division=0
        ),
    }


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("ohe", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                CATEGORICAL_FEATURES,
            ),
            (
                "num",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                NUMERIC_FEATURES,
            ),
        ]
    )


def train_and_evaluate() -> Dict[str, Any]:
    """Train Logistic Regression and Random Forest, compare against rule baseline, save artifacts."""
    if not TRAIN_PATH.exists() or not TEST_PATH.exists():
        raise FileNotFoundError("Synthetic train/test CSVs missing. Run Phase 1 generator first.")

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_csv(TRAIN_PATH)
    test_df = pd.read_csv(TEST_PATH)

    # Leakage verification
    overlap = set(train_df["scenario_group_id"]).intersection(set(test_df["scenario_group_id"]))
    assert len(overlap) == 0, f"Scenario group leakage found: {overlap}"

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN]
    groups_train = train_df["scenario_group_id"]

    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df[TARGET_COLUMN]

    gkf = GroupKFold(n_splits=5)

    # 1. Logistic Regression
    lr_pipe = Pipeline(
        steps=[
            ("preprocessor", _build_preprocessor()),
            ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
        ]
    )
    lr_cv = cross_val_score(lr_pipe, X_train, y_train, cv=gkf, groups=groups_train, scoring="f1_macro")
    lr_pipe.fit(X_train, y_train)
    lr_preds = lr_pipe.predict(X_test)
    lr_eval = _evaluate_predictions(y_test, lr_preds)
    lr_eval["cv_f1_macro_mean"] = round(float(np.mean(lr_cv)), 4)
    lr_eval["cv_f1_macro_std"] = round(float(np.std(lr_cv)), 4)

    # 2. Random Forest
    rf_pipe = Pipeline(
        steps=[
            ("preprocessor", _build_preprocessor()),
            (
                "classifier",
                RandomForestClassifier(n_estimators=150, max_depth=8, random_state=42),
            ),
        ]
    )
    rf_cv = cross_val_score(rf_pipe, X_train, y_train, cv=gkf, groups=groups_train, scoring="f1_macro")
    rf_pipe.fit(X_train, y_train)
    rf_preds = rf_pipe.predict(X_test)
    rf_eval = _evaluate_predictions(y_test, rf_preds)
    rf_eval["cv_f1_macro_mean"] = round(float(np.mean(rf_cv)), 4)
    rf_eval["cv_f1_macro_std"] = round(float(np.std(rf_cv)), 4)

    # Feature importance from Random Forest
    feature_names = list(rf_pipe.named_steps["preprocessor"].get_feature_names_out())
    importances = rf_pipe.named_steps["classifier"].feature_importances_
    top_features = sorted(
        [
            {"feature": name.replace("cat__", "").replace("num__", ""), "importance": round(float(imp), 4)}
            for name, imp in zip(feature_names, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:10]

    # 3. Rule-Based Heuristic Baseline
    baseline_preds = _rule_based_baseline_predict(test_df)
    baseline_eval = _evaluate_predictions(y_test, baseline_preds)

    # Save trained models
    joblib.dump(lr_pipe, ARTIFACTS_DIR / "logistic_regression.joblib")
    joblib.dump(rf_pipe, ARTIFACTS_DIR / "random_forest.joblib")

    metrics_payload = {
        "dataset_summary": {
            "train_rows": len(train_df),
            "test_rows": len(test_df),
            "train_scenario_groups": int(train_df["scenario_group_id"].nunique()),
            "test_scenario_groups": int(test_df["scenario_group_id"].nunique()),
            "scenario_group_overlap": 0,
            "label_origin": "SIMULATED_MENDELIAN_RULE_SYNTHETIC",
        },
        "models": {
            "logistic_regression": lr_eval,
            "random_forest": rf_eval,
            "rule_based_baseline": baseline_eval,
        },
        "top_feature_importances_rf": top_features,
        "disclaimer": (
            "Experimental ML condition-ranking module evaluated solely on synthetic rule-derived data. "
            "Performance reflects reproduction of simulated Mendelian rules rather than real-world clinical accuracy. "
            "ML outputs NEVER override deterministic Mendelian inheritance rules."
        ),
    }

    (ARTIFACTS_DIR / "evaluation_metrics.json").write_text(
        json.dumps(metrics_payload, indent=2), encoding="utf-8"
    )

    feat_rows = "\n".join(
        f"| `{f['feature']}` | {f['importance']:.4f} |" for f in top_features
    )

    report_md = f"""# Phase 6: Machine-Learning Evaluation Report (Synthetic Cohort)

> **Critical Methodological Disclosure:** Dataset B labels (`High_Risk`, `Carrier_Risk`, `Low_Risk`, `Insufficient_Info`) are simulated directly from deterministic Mendelian rules. Therefore, ML accuracy measures how well Logistic Regression and Random Forest **reproduce simulated rule patterns** across unseen genotype combinations—it does **not** represent real-world clinical predictive accuracy. ML predictions **never** override the deterministic genetic engine.

## 1. Dataset & Leakage Prevention
- **Train Rows:** {len(train_df)} ({train_df['scenario_group_id'].nunique()} distinct scenario groups)
- **Test Rows:** {len(test_df)} ({test_df['scenario_group_id'].nunique()} distinct scenario groups)
- **Cross-Validation:** 5-fold `GroupKFold` grouped by `scenario_group_id`
- **Train/Test Group Overlap:** `0`

## 2. Model Comparison on Held-Out Test Set

| Model | Test Accuracy | Macro Precision | Macro Recall | Macro F1 | 5-Fold GroupCV F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** | {lr_eval['accuracy']} | {lr_eval['precision_macro']} | {lr_eval['recall_macro']} | {lr_eval['f1_macro']} | {lr_eval['cv_f1_macro_mean']} ± {lr_eval['cv_f1_macro_std']} |
| **Random Forest** | {rf_eval['accuracy']} | {rf_eval['precision_macro']} | {rf_eval['recall_macro']} | {rf_eval['f1_macro']} | {rf_eval['cv_f1_macro_mean']} ± {rf_eval['cv_f1_macro_std']} |
| **Rule-Based Heuristic Baseline** | {baseline_eval['accuracy']} | {baseline_eval['precision_macro']} | {baseline_eval['recall_macro']} | {baseline_eval['f1_macro']} | N/A |

## 3. Random Forest Top Feature Importances

| Feature | Importance |
| :--- | :---: |
{feat_rows}
"""
    EVAL_REPORT_PATH.write_text(report_md, encoding="utf-8")
    return metrics_payload


if __name__ == "__main__":
    print(json.dumps(train_and_evaluate(), indent=2))
