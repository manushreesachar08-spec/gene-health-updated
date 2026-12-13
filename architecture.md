# GenHealth — System Architecture

> **Scope:** Educational academic decision-support prototype using synthetic records and public-domain medical references only.

## 1. System Architecture Diagram

```mermaid
flowchart TD
    UI["React + Vite + Tailwind + React Flow UI"]
    DP["Doctor Portal (/patients, /family-tree, /genetic-analysis, /assistant, /reports, /settings)"]
    PP["Patient Portal (/patient-portal)"]
    API["FastAPI REST API & Security Layer (JWT RBAC, Consent, Rate Limit, AES-256-GCM, AuditLog)"]
    GEN["Deterministic Mendelian Engine (AR, AD, X-Linked)"]
    RAG["ChromaDB + Gemini 2.5 Flash RAG (De-identified Context & Guardrails)"]
    ML["Experimental ML Ranking (Logistic Regression & Random Forest)"]
    PDF["ReportLab PDF Assessment Generator"]
    DB["SQLite Database & Persistent ChromaDB Vector Store"]

    UI --> DP
    UI --> PP
    DP --> API
    PP --> API
    API --> GEN
    API --> RAG
    API --> ML
    API --> PDF
    API --> DB
    RAG --> GEN
    RAG --> DB
```

## 2. High-Level Layered Architecture

1. **Presentation Layer (`frontend/` — React 18, Vite, Tailwind CSS, React Flow):**
   - Dual-role SPA separating **Doctor Portal** (`/`, `/patients`, `/family-tree`, `/genetic-analysis`, `/assistant`, `/reports`, `/settings`) and **Patient Portal** (`/patient-portal`) plus public **Landing Page** (`/welcome`) and dual-role **Login/Register** (`/login`, `/register`).
   - Interactive 3-generation pedigree visualization built with `reactflow`, displaying Maternal and Paternal lineages separately with 4 status colors (Red = Affected, Champagne/Orange = Confirmed Carrier, Bio Jade/Green = No Known Condition, Grey = Unknown Status).
2. **API & Security Layer (`backend/main.py`, `backend/api/`, `backend/security/`):**
   - FastAPI REST API with CORS configuration, sliding-window login rate limiting, PBKDF2-HMAC-SHA256 password hashing, role-scoped JWT tokens (`doctor` vs. `patient`), consent verification (`DoctorPatientConsent`), AES-256-GCM field-level encryption, immutable `AuditLog` tracking, and medical output/citation guardrails.
3. **Deterministic Genetic Risk Engine (`backend/genetic_engine/inheritance.py`):**
   - Independent validated rules per inheritance mode:
     - **Autosomal Recessive:** Beta-Thalassemia (`HBB`), Sickle Cell Disease (`HBB`), Cystic Fibrosis (`CFTR`).
     - **Autosomal Dominant:** Huntington Disease (`HTT`).
     - **X-Linked Recessive:** Hemophilia A (`F8`), Duchenne Muscular Dystrophy (`DMD`) with sex-stratified XY/XX probabilities.
   - Enforces `insufficient_information` on `Unknown` parental status and prohibits inferring carrier status from family history.
4. **RAG Clinical Knowledge Pipeline (`backend/data_pipeline/`, `backend/rag/`, `backend/services/assistant_service.py`):**
   - **Data & Chunking:** Fetches public-domain NIH MedlinePlus Genetics sources (`data/raw/`), cleans & enriches screening-stage taxonomy (`data/cleaned/`), and segments into 90 provenance-tagged chunks (`data/processed/medical_chunks.jsonl`).
   - **Vector Store:** Persistent ChromaDB (`backend/chroma_db/`) using `all-MiniLM-L6-v2` (384-dim ONNX) embeddings with disease metadata filtering.
   - **Generation:** De-identifies patient context (zero PII sent externally), retrieves top-$k$ chunks, and synthesizes answers via live Gemini API (`gemini-2.5-flash`) or deterministic evidence synthesis fallback.
5. **Experimental ML Ranking (`backend/ml/`):**
   - Logistic Regression and Random Forest classifiers trained on grouped synthetic data (`data/synthetic/`) with `GroupKFold` CV (`0` group overlap). Operates purely as an experimental read-only condition-ranking signal and **never** overrides Mendelian inheritance rules.
6. **PDF Reporting (`backend/services/report_service.py`):**
   - ReportLab generator producing structured patient/partner, 3-generation pedigree, parental genotype, Punnett square, missing-info, screening taxonomy, limitation, and citation reports with mandatory educational prototype disclaimers.
