# Phase 6: Machine-Learning Evaluation Report (Synthetic Cohort)

> **Critical Methodological Disclosure:** Dataset B labels (`High_Risk`, `Carrier_Risk`, `Low_Risk`, `Insufficient_Info`) are simulated directly from deterministic Mendelian rules. Therefore, ML accuracy measures how well Logistic Regression and Random Forest **reproduce simulated rule patterns** across unseen genotype combinations—it does **not** represent real-world clinical predictive accuracy. ML predictions **never** override the deterministic genetic engine.

## 1. Dataset & Leakage Prevention
- **Train Rows:** 839 (57 distinct scenario groups)
- **Test Rows:** 361 (24 distinct scenario groups)
- **Cross-Validation:** 5-fold `GroupKFold` grouped by `scenario_group_id`
- **Train/Test Group Overlap:** `0`

## 2. Model Comparison on Held-Out Test Set

| Model | Test Accuracy | Macro Precision | Macro Recall | Macro F1 | 5-Fold GroupCV F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** | 0.8006 | 0.6689 | 0.7121 | 0.6868 | 0.891 ± 0.1486 |
| **Random Forest** | 0.8809 | 0.9215 | 0.7892 | 0.7713 | 0.9476 ± 0.0968 |
| **Rule-Based Heuristic Baseline** | 0.8809 | 0.9215 | 0.7892 | 0.7713 | N/A |

## 3. Random Forest Top Feature Importances

| Feature | Importance |
| :--- | :---: |
| `missing_info_count` | 0.2114 |
| `unknown_status_flag` | 0.1580 |
| `mother_status_non_carrier` | 0.1011 |
| `father_status_unknown` | 0.0823 |
| `father_status_non_carrier` | 0.0600 |
| `mother_status_unknown` | 0.0541 |
| `mother_status_affected` | 0.0384 |
| `mother_affected` | 0.0355 |
| `mother_status_carrier` | 0.0296 |
| `mother_confirmed_carrier` | 0.0261 |
