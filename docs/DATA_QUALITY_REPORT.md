# Phase 1: Data Quality & Source Registry Report

**Generated:** Automated validation via `backend/data_pipeline/validate_datasets.py`

## 1. Dataset A — Medical Knowledge Base
- **Cleaned Documents:** 6 (covering all 6 required hereditary disorders: Beta-thalassemia, Sickle cell disease, Cystic fibrosis, Huntington disease, Hemophilia A, Duchenne muscular dystrophy)
- **Source Registry Entries:** 15 (14 verified HTTP-accessible public URLs)
- **Primary Corpus License:** Public Domain (U.S. Government / NIH NLM MedlinePlus Genetics) + verified NCBI GeneReviews / ClinVar / ACMG / gnomAD metadata
- **Schema Checks:** All documents preserve `document_id`, `source_title`, `source_url`, `license`, `fetched_at`, and distinct sections for `Carrier Status`, `Pre-Conception Carrier Screening`, `Prenatal Screening vs. Diagnostic Testing`, and `Genetic Counselling & Clinical Limitations`.

## 2. Dataset B — Synthetic Genetic Dataset (ML Experimentation)
- **Total Records:** 1200 (`data/synthetic/synthetic_genetic_cohort.csv`)
- **Grouped Train / Test Split:** 839 train rows (57 scenario groups) / 361 test rows (24 scenario groups)
- **Train/Test Group Overlap:** `0` (verified zero scenario leakage)
- **Unknown vs. Non-Carrier Separation:** All 593 rows with `unknown_status_flag = 1` map strictly to `Insufficient_Info` (never assumed unaffected).
- **Label Distribution:** {"Insufficient_Info": 593, "High_Risk": 334, "Carrier_Risk": 176, "Low_Risk": 97}
- **Label Origin:** `SIMULATED_MENDELIAN_RULE_SYNTHETIC` (simulated rules only; never presented as clinical accuracy).

## 3. Dataset C — Synthetic Patient Profiles
- **Additional Profiles:** 2 synthetic couple records (`GB-1006`, `GB-1007`) with 3-generation family histories covering Autosomal Dominant and X-Linked Recessive scenarios (`data/synthetic/synthetic_patient_profiles.json`), preserving existing seeded MVP records (`GB-1001` through `GB-1005`).
- **PII Check:** 100% synthetic `@example.org` emails and `+1-555-xxxx` phone numbers.
