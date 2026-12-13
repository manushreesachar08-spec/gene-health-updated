"""Live verification script testing all 6 supported disorders against Gemini 2.5 Flash + ChromaDB."""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.patient import Patient
from services.assistant_service import RAGClinicalAssistant


def main():
    assistant = RAGClinicalAssistant()
    cases = [
        ("beta_thalassemia", "carrier", "carrier", "Explain Beta-Thalassemia inheritance risk and pre-conception carrier screening.", "MP-BETA-THAL"),
        ("sickle_cell", "carrier", "unknown", "What information is missing for Sickle Cell Disease and why can't risk be calculated?", "MP-SICKLE-CELL"),
        ("cystic_fibrosis", "non_carrier", "carrier", "Distinguish pre-conception carrier screening from prenatal diagnostic testing for Cystic Fibrosis.", "MP-CYSTIC-FIBROSIS"),
        ("huntington_disease", "affected", "non_carrier", "Explain Huntington Disease autosomal dominant inheritance risk.", "MP-HUNTINGTON"),
        ("hemophilia_a", "carrier", "non_carrier", "Explain X-linked recessive inheritance and carrier testing for Hemophilia A.", "MP-HEMOPHILIA-A"),
        ("duchenne_md", "non_carrier", "affected", "What are the limitations of Duchenne Muscular Dystrophy carrier testing?", "MP-DMD"),
    ]

    results = []
    for cond_key, m_st, f_st, question, expected_prefix in cases:
        patient = Patient(
            id=99,
            patient_code="GB-LIVE-TEST",
            full_name="Synthetic Confidential Name",
            age=29,
            gender="Female",
            contact_phone="+1-555-0000",
            contact_email="synthetic@example.org",
            partner_name="Synthetic Partner Name",
            carrier_status=m_st,
            partner_carrier_status=f_st,
            primary_condition_interest=cond_key,
        )
        res = assistant.answer_question(
            question=question,
            patient=patient,
            family_members=[],
            latest_assessment=None,
        )
        assert res["llm_connected"] is True, f"Expected live Gemini for {cond_key}, got {res['rag_backend']}"
        assert res["is_demo_mode"] is False
        assert any(c["id"].startswith(expected_prefix) for c in res["citations"])
        assert "Synthetic Confidential Name" not in res["answer"]
        assert "Synthetic Partner Name" not in res["answer"]
        results.append(
            {
                "condition_key": cond_key,
                "llm_connected": res["llm_connected"],
                "rag_backend": res["rag_backend"],
                "citations": [c["id"] for c in res["citations"]],
                "answer_length": len(res["answer"]),
            }
        )

    print(json.dumps({"all_six_disorders_live_verified": True, "results": results}, indent=2))


if __name__ == "__main__":
    main()
