"""Tests for Phase 7 & 8: Patient Portal, Consent, RBAC, AES-256-GCM Encryption, Audit Logs & Guardrails."""

import asyncio
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import SessionLocal, init_db
from main import app
from models.audit_log import AuditLog
from models.clinical_note import ClinicalNote
from models.patient import Patient
from security.encryption import decrypt_field, encrypt_field
from security.guardrails import sanitize_medical_output, verify_citations
from security.rate_limit import login_rate_limiter
from services.seed_service import (
    DEMO_DOCTOR_EMAIL,
    DEMO_DOCTOR_PASSWORD,
    DEMO_PATIENT_EMAIL,
    DEMO_PATIENT_PASSWORD,
    seed_initial_data,
)


def test_aes256_gcm_roundtrip_and_guardrails():
    secret_text = "Synthetic genetic note: HbA2=4.9%"
    ct = encrypt_field(secret_text)
    assert ct.startswith("aes256gcm:")
    assert secret_text not in ct
    assert decrypt_field(ct) == secret_text
    # Legacy unencrypted strings pass through safely
    assert decrypt_field("legacy plaintext") == "legacy plaintext"

    # Guardrails reject fabricated citation IDs
    verified = verify_citations(
        [
            {"id": "MP-BETA-THAL__C001", "title": "Real Chunk"},
            {"id": "FAKE-JOURNAL-999", "title": "Fabricated Citation"},
        ]
    )
    assert len(verified) == 1
    assert verified[0]["id"] == "MP-BETA-THAL__C001"

    cleaned = sanitize_medical_output("You definitely have beta-thalassemia major.")
    assert "definitely have" not in cleaned.lower()


async def _run_portal_and_security_flow():
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    login_rate_limiter.reset(f"doctor:{DEMO_DOCTOR_EMAIL}")
    login_rate_limiter.reset(f"patient:{DEMO_PATIENT_EMAIL}")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Login as Demo Doctor & Demo Patient
        doc_login = await client.post(
            "/api/auth/login",
            json={"email": DEMO_DOCTOR_EMAIL, "password": DEMO_DOCTOR_PASSWORD},
        )
        assert doc_login.status_code == 200
        doc_token = doc_login.json()["access_token"]
        doc_id = doc_login.json()["doctor"]["id"]
        doc_headers = {"Authorization": f"Bearer {doc_token}"}

        pat_login = await client.post(
            "/api/patient-portal/login",
            json={"email": DEMO_PATIENT_EMAIL, "password": DEMO_PATIENT_PASSWORD},
        )
        assert pat_login.status_code == 200
        pat_token = pat_login.json()["access_token"]
        pat_id = pat_login.json()["account"]["patient_id"]
        pat_headers = {"Authorization": f"Bearer {pat_token}"}

        # 2. RBAC: Patient token blocked from Doctor endpoints; Doctor token blocked from Patient Portal
        assert (await client.get("/api/patients", headers=pat_headers)).status_code == 403
        assert (await client.get("/api/audit/logs", headers=pat_headers)).status_code == 403
        assert (await client.get("/api/patient-portal/dashboard", headers=doc_headers)).status_code == 403

        # 3. Patient dashboard & synthetic report upload (encrypted at rest)
        dash = await client.get("/api/patient-portal/dashboard", headers=pat_headers)
        assert dash.status_code == 200
        assert dash.json()["patient"]["patient_code"] == "GB-1001"

        # Path traversal filename must be rejected with 400
        bad_upload = await client.post(
            "/api/patient-portal/reports/upload",
            headers=pat_headers,
            json={
                "title": "Path Traversal Attempt",
                "file_name": "../bad_name.txt",
                "file_type": "txt",
                "summary_text": "Synthetic summary",
            },
        )
        assert bad_upload.status_code == 400

        upload_res = await client.post(
            "/api/patient-portal/reports/upload",
            headers=pat_headers,
            json={
                "title": "Test Synthetic Lab Note",
                "file_name": "synthetic_lab_note.txt",
                "file_type": "txt",
                "summary_text": "Synthetic confidential summary text 123",
            },
        )
        assert upload_res.status_code == 201
        assert upload_res.json()["file_name"] == "synthetic_lab_note.txt"

        # 4. Consent revocation blocks doctor access immediately; re-granting restores access
        revoke = await client.post(
            "/api/patient-portal/consent",
            headers=pat_headers,
            json={"doctor_id": doc_id, "status": "revoked"},
        )
        assert revoke.status_code == 200
        assert (await client.get(f"/api/patients/{pat_id}", headers=doc_headers)).status_code == 403
        assert (await client.get(f"/api/cds/patient/{pat_id}", headers=doc_headers)).status_code == 403

        grant = await client.post(
            "/api/patient-portal/consent",
            headers=pat_headers,
            json={"doctor_id": doc_id, "status": "granted"},
        )
        assert grant.status_code == 200
        cds_res = await client.get(f"/api/cds/patient/{pat_id}", headers=doc_headers)
        assert cds_res.status_code == 200
        assert "pre_conception_carrier_screening" in cds_res.json()["screening_taxonomy"]
        assert "prenatal_diagnostic_testing" in cds_res.json()["screening_taxonomy"]

        # 5. Encrypted clinical note saved by doctor & verified as ciphertext in SQLite
        note_res = await client.post(
            f"/api/cds/patient/{pat_id}/notes",
            headers=doc_headers,
            json={
                "screening_stage": "pre_conception_carrier_screening",
                "review_status": "Clinician Reviewed",
                "note_text": "Confidential encrypted clinician review note XYZ",
            },
        )
        assert note_res.status_code == 201
        assert note_res.json()["note_text"] == "Confidential encrypted clinician review note XYZ"

        db = SessionLocal()
        try:
            raw_note = db.query(ClinicalNote).filter(ClinicalNote.id == note_res.json()["id"]).first()
            assert raw_note.note_text.startswith("aes256gcm:")
            assert "Confidential encrypted clinician review note XYZ" not in raw_note.note_text
            audit_count = db.query(AuditLog).count()
            assert audit_count >= 4
        finally:
            db.close()

        # 6. Audit logs endpoint works for doctor
        audit_res = await client.get("/api/audit/logs?limit=10", headers=doc_headers)
        assert audit_res.status_code == 200
        assert len(audit_res.json()["logs"]) >= 4


def test_patient_portal_consent_rbac_encryption_and_audit():
    asyncio.run(_run_portal_and_security_flow())
