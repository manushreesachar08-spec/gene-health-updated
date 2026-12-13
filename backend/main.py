"""FastAPI entrypoint for GeneBridge AI."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load optional local .env files (never overrides explicit environment variables)
_ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT_DIR / ".env", override=False)
load_dotenv(Path(__file__).resolve().parent / ".env", override=False)

from api import audit, auth, cds, family, genetics, ml, patient_portal, patients, reports
from database.connection import SessionLocal, init_db
from services.seed_service import seed_initial_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite schema and seed synthetic demo records if empty."""
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="GeneBridge AI API",
    description=(
        "Educational decision-support prototype for AI-Powered Ancestral Genetic Risk "
        "Assessment and Clinical Decision Support. Not a clinically validated diagnostic system."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

raw_origins = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
)
allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(patient_portal.router)
app.include_router(patients.router)
app.include_router(family.router)
app.include_router(genetics.router)
app.include_router(ml.router)
app.include_router(cds.router)
app.include_router(audit.router)
app.include_router(reports.router)


@app.get("/api/health", tags=["System"])
def health_check():
    """Health check endpoint confirming FastAPI and database readiness."""
    return {
        "status": "ok",
        "service": "GeneBridge AI Backend",
        "version": "2.0.0",
        "mode": "academic_prototype",
    }
