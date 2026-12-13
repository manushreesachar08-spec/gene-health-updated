"""Optional live Gemini API smoke verification script.

Reads GEMINI_API_KEY and GEMINI_MODEL from environment or local .env file.
Never prints or exposes the API key. Exits cleanly with an honest pending message
if GEMINI_API_KEY is not configured.
"""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.patient import Patient
from services.assistant_service import RAGClinicalAssistant


def main():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print(
            json.dumps(
                {
                    "live_gemini_verified": False,
                    "reason": "GEMINI_API_KEY is not set in environment or .env. Skipping live API call.",
                },
                indent=2,
            )
        )
        return

    assistant = RAGClinicalAssistant()
    patient = Patient(
        id=1,
        patient_code="GB-1001",
        full_name="Synthetic Verification Patient",
        age=29,
        gender="Female",
        carrier_status="carrier",
        partner_carrier_status="carrier",
        primary_condition_interest="beta_thalassemia",
    )
    res = assistant.answer_question(
        question="Explain the inheritance risk for Beta-Thalassemia and distinguish pre-conception carrier screening from prenatal diagnostic testing.",
        patient=patient,
        family_members=[],
        latest_assessment=None,
    )
    print(
        json.dumps(
            {
                "live_gemini_verified": res["llm_connected"],
                "rag_backend": res["rag_backend"],
                "citations_count": len(res["citations"]),
                "citation_ids": [c["id"] for c in res["citations"]],
                "answer_preview": res["answer"][:400],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
