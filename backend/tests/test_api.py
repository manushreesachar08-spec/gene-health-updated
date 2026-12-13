"""Integration tests for FastAPI endpoints, database seeding, CRUD, genetics, and PDF generation."""

import asyncio
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import SessionLocal, init_db
from main import app
from services.seed_service import DEMO_DOCTOR_EMAIL, DEMO_DOCTOR_PASSWORD, seed_initial_data


async def _run_api_workflow():
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Health check
        health = await client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        # 2. Protected route rejects unauthenticated access
        unauth = await client.get("/api/patients")
        assert unauth.status_code == 401

        # 3. Demo doctor login
        login = await client.post(
            "/api/auth/login",
            json={"email": DEMO_DOCTOR_EMAIL, "password": DEMO_DOCTOR_PASSWORD},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 4. Dashboard stats
        stats = await client.get("/api/dashboard/stats", headers=headers)
        assert stats.status_code == 200
        assert stats.json()["total_patients"] >= 5

        # 5. Create patient
        new_patient_res = await client.post(
            "/api/patients",
            headers=headers,
            json={
                "full_name": "Test Synthetic Patient",
                "age": 29,
                "gender": "Female",
                "contact_phone": "+1-555-9999",
                "partner_name": "Test Partner",
                "partner_age": 30,
                "carrier_status": "carrier",
                "partner_carrier_status": "carrier",
                "primary_condition_interest": "beta_thalassemia",
            },
        )
        assert new_patient_res.status_code == 201
        patient_id = new_patient_res.json()["id"]

        # 6. Edit patient
        edit_res = await client.put(
            f"/api/patients/{patient_id}",
            headers=headers,
            json={"partner_medical_history": "Updated partner clinical note"},
        )
        assert edit_res.status_code == 200
        assert edit_res.json()["partner_medical_history"] == "Updated partner clinical note"

        # 7. Add & edit family member
        fam_res = await client.post(
            f"/api/patients/{patient_id}/family",
            headers=headers,
            json={
                "name": "Maternal Test Mother",
                "relationship_type": "Mother",
                "lineage": "maternal",
                "generation": 2,
                "known_condition": "Beta-Thalassemia",
                "genetic_status": "confirmed_carrier",
            },
        )
        assert fam_res.status_code == 201
        member_id = fam_res.json()["id"]

        fam_edit = await client.put(
            f"/api/patients/{patient_id}/family/{member_id}",
            headers=headers,
            json={"notes": "Confirmed by HPLC"},
        )
        assert fam_edit.status_code == 200
        assert fam_edit.json()["notes"] == "Confirmed by HPLC"

        # 8. Genetic calculation (known carriers)
        calc_res = await client.post(
            "/api/genetics/calculate",
            headers=headers,
            json={
                "patient_id": patient_id,
                "condition_key": "beta_thalassemia",
                "mother_status": "carrier",
                "father_status": "carrier",
                "save_assessment": True,
            },
        )
        assert calc_res.status_code == 200
        calc_json = calc_res.json()
        assert calc_json["affected_probability"] == 25.0
        assert calc_json["carrier_probability"] == 50.0
        assert calc_json["unaffected_non_carrier_probability"] == 25.0

        # 9. Unknown genetic status handling
        unknown_res = await client.post(
            "/api/genetics/calculate",
            headers=headers,
            json={
                "patient_id": patient_id,
                "condition_key": "sickle_cell",
                "mother_status": "carrier",
                "father_status": "unknown",
                "save_assessment": False,
            },
        )
        assert unknown_res.status_code == 200
        assert unknown_res.json()["calculation_status"] == "insufficient_information"

        # 10. AI Assistant RAG endpoint (supports Live Gemini mode and fallback mode)
        assist_res = await client.post(
            "/api/assistant/query",
            headers=headers,
            json={"patient_id": patient_id, "question": "Explain the possible inheritance risk."},
        )
        assert assist_res.status_code == 200
        assist_json = assist_res.json()
        assert assist_json["is_demo_mode"] is (not assist_json["llm_connected"])
        assert len(assist_json["citations"]) >= 1

        # 11. PDF Report generation
        pdf_res = await client.post(
            "/api/reports/generate",
            headers=headers,
            json={"patient_id": patient_id},
        )
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF")

        # 12. Delete test patient
        del_res = await client.delete(f"/api/patients/{patient_id}", headers=headers)
        assert del_res.status_code == 200


def test_full_api_workflow():
    asyncio.run(_run_api_workflow())
