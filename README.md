# GenHealth — Pre-Conception Hereditary Risk & Clinical Decision Support Platform

> **Educational Decision-Support Prototype:** Built for academic demonstration using synthetic patient records and public-domain medical references (NIH MedlinePlus Genetics). It is **not** a clinically validated diagnostic system, and all outputs remain subject to qualified clinical review.

## Key Capabilities

- **Dual Portals & RBAC:** Separate **Doctor Portal** (`/`) and **Patient Portal** (`/patient-portal`) with role-scoped JWT authentication, PBKDF2-HMAC-SHA256 salted passwords, and login rate limiting.
- **Consent-Based Access & Security:** Explicit `DoctorPatientConsent` grant/revoke control, AES-256-GCM field-level encryption for sensitive records, and immutable `AuditLog` trails.
- **Three-Generation Pedigree (`React Flow`):** Interactive Maternal & Paternal ancestral family trees with color-coded status indicators (Red = Affected, Orange = Confirmed Carrier, Green = No Known Condition, Grey = Unknown Status).
- **Validated Mendelian Genetic Engine:** Independent rule modules for **Autosomal Recessive** (`Beta-Thalassemia`, `Sickle Cell Disease`, `Cystic Fibrosis`), **Autosomal Dominant** (`Huntington Disease`), and sex-stratified **X-Linked Recessive** (`Hemophilia A`, `Duchenne Muscular Dystrophy`) inheritance with strict `Unknown` guardrails.
- **Evidence-Based ChromaDB RAG Assistant:** Persistent vector store (`all-MiniLM-L6-v2` ONNX embeddings across 90 verified chunks), disease metadata filtering, de-identified prompt context (no PII sent externally), citation verification, and optional `GEMINI_API_KEY` live generation.
- **Experimental ML Benchmarking (Non-Overriding):** Logistic Regression & Random Forest trained on grouped synthetic cohorts (`GroupKFold` CV, `0` group overlap) for experimental condition ranking only.
- **ReportLab PDF Reports:** Downloadable clinical summary PDFs distinguishing pre-conception carrier screening, prenatal screening, and prenatal diagnostic testing.

## Local Quick Start

### 1. Backend (FastAPI + SQLite + ChromaDB)

```powershell
cd backend
.\.venv\Scripts\python.exe init_db_script.py
.\.venv\Scripts\uvicorn.exe main:app --reload --host 127.0.0.1 --port 8000
```

- **Swagger API Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/api/health`

### 2. Frontend (React + Vite + Tailwind CSS + React Flow)

```powershell
cd frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

- **Landing Page:** `http://127.0.0.1:5173/welcome`
- **App / Login:** `http://127.0.0.1:5173/login`

## Demo Login Credentials (Local Development Only)

- **Doctor Portal:** `dr.sharma@genebridge.demo` / `GeneBridge2026!`
- **Patient Portal:** `priya.nair@patient.demo` / `PatientDemo2026!`

*(Demo auth is automatically suppressed when `ENVIRONMENT=production` and `ENABLE_DEMO_AUTH=false`.)*

## Environment Variables

See [`.env.example`](.env.example):
- `ENVIRONMENT`: `development` or `production`
- `ENABLE_DEMO_AUTH`: `true` (dev) / `false` (production)
- `GENEBRIDGE_JWT_SECRET`: Strong random secret (required in production)
- `GENEBRIDGE_ENCRYPTION_KEY`: Base64 32-byte key for AES-256-GCM (required in production)
- `GEMINI_API_KEY` *(optional)*: Enables live Gemini generation on top of ChromaDB retrieval
- `CORS_ORIGINS`: Comma-separated allowed frontend origins
- `VITE_API_URL`: Frontend API base URL

## GitHub & Render Deployment

1. Push repository to GitHub (`.gitignore` excludes `.env`, `.venv/`, `node_modules/`, `*.db`, `backend/chroma_db/`, `frontend/dist/`).
2. Connect repository to **Render** using [`render.yaml`](render.yaml):
   - **`genebridge-ai-api`** mounts a persistent disk at `/var/data` (`GENEBRIDGE_DB_PATH=/var/data/genebridge.db`, `GENEBRIDGE_CHROMA_PATH=/var/data/chroma_db`) and sets `ENVIRONMENT=production` + `ENABLE_DEMO_AUTH=false`.
   - **`genebridge-ai-web`** builds `frontend/dist` with SPA rewrite `/* -> /index.html`.
3. Optionally set `GEMINI_API_KEY` and update `CORS_ORIGINS` / `VITE_API_URL` in Render Dashboard with your assigned Render URLs.
