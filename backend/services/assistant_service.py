"""Clinical AI Assistant service with Phase 4 ChromaDB RAG + configurable Gemini SDK.

Implements the 9-step RAG workflow:
1. Receive clinician/user question.
2. Identify relevant hereditary condition.
3. Retrieve medical evidence from ChromaDB.
4. Retrieve authorized, non-identifying synthetic genetic context.
5. Obtain calculated inheritance probabilities from the Python genetic engine.
6. Construct grounded prompt isolating untrusted retrieved text.
7. Generate explanation via official Google Gen AI SDK (`google-genai`) when GEMINI_API_KEY is set.
8. Validate citations, genetic probabilities, and diagnostic phrasing.
9. Return response clearly distinguishing Live Gemini mode vs. Deterministic Evidence Synthesis fallback.
"""

import logging
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

from genetic_engine.inheritance import calculate_genetic_risk
from models.assessment import Assessment
from models.family_member import FamilyMember
from models.patient import Patient
from rag.prompts import (
    SYSTEM_INSTRUCTION,
    build_deidentified_patient_context,
    build_rag_prompt,
)
from rag.retriever import identify_condition, retrieve_evidence
from security.guardrails import (
    sanitize_inline_citations,
    sanitize_medical_output,
    validate_genetic_probabilities,
    verify_citations,
)


CURATED_MEDICAL_REFERENCES: List[Dict[str, str]] = [
    {
        "id": "MP-BETA-THAL",
        "title": "MedlinePlus Genetics: Beta thalassemia",
        "source": "U.S. National Library of Medicine (NIH)",
        "year": "2024",
        "summary": "Public-domain summary of HBB autosomal recessive beta-thalassemia, carrier state, and genetic inheritance.",
        "url": "https://medlineplus.gov/genetics/condition/beta-thalassemia/",
    },
    {
        "id": "MP-SICKLE-CELL",
        "title": "MedlinePlus Genetics: Sickle cell disease",
        "source": "U.S. National Library of Medicine (NIH)",
        "year": "2024",
        "summary": "Public-domain summary of HBB sickle cell disease vs. sickle cell trait (HbAS) carrier status.",
        "url": "https://medlineplus.gov/genetics/condition/sickle-cell-disease/",
    },
    {
        "id": "MP-CYSTIC-FIBROSIS",
        "title": "MedlinePlus Genetics: Cystic fibrosis",
        "source": "U.S. National Library of Medicine (NIH)",
        "year": "2024",
        "summary": "Public-domain summary of CFTR autosomal recessive inheritance and carrier screening considerations.",
        "url": "https://medlineplus.gov/genetics/condition/cystic-fibrosis/",
    },
    {
        "id": "MP-HUNTINGTON",
        "title": "MedlinePlus Genetics: Huntington disease",
        "source": "U.S. National Library of Medicine (NIH)",
        "year": "2024",
        "summary": "Public-domain summary of HTT autosomal dominant CAG repeat expansion inheritance.",
        "url": "https://medlineplus.gov/genetics/condition/huntington-disease/",
    },
    {
        "id": "MP-HEMOPHILIA-A",
        "title": "MedlinePlus Genetics: Hemophilia",
        "source": "U.S. National Library of Medicine (NIH)",
        "year": "2024",
        "summary": "Public-domain summary of F8 X-linked recessive inheritance and female carrier considerations.",
        "url": "https://medlineplus.gov/genetics/condition/hemophilia/",
    },
    {
        "id": "MP-DMD",
        "title": "MedlinePlus Genetics: Duchenne and Becker muscular dystrophy",
        "source": "U.S. National Library of Medicine (NIH)",
        "year": "2024",
        "summary": "Public-domain summary of DMD X-linked recessive inheritance, carrier testing, and diagnostic considerations.",
        "url": "https://medlineplus.gov/genetics/condition/duchenne-and-becker-muscular-dystrophy/",
    },
    {
        "id": "REF-ACMG-2021",
        "title": "Screening for Autosomal Recessive and X-Linked Conditions During Pregnancy and Preconception",
        "source": "American College of Medical Genetics and Genomics (ACMG)",
        "year": "2021",
        "summary": "Establishes tiered carrier screening guidance and distinguishes pre-conception screening from prenatal diagnostic testing.",
        "url": "https://www.gimjournal.org/article/S1098-3600(21)05079-4/fulltext",
    },
]


class BaseClinicalAssistant(ABC):
    """Abstract interface for ChromaDB + LLM RAG clinical assistants."""

    @abstractmethod
    def answer_question(
        self,
        question: str,
        patient: Optional[Patient],
        family_members: List[FamilyMember],
        latest_assessment: Optional[Assessment],
    ) -> Dict[str, Any]:
        """Return a structured, citation-backed clinical decision-support answer."""


class RAGClinicalAssistant(BaseClinicalAssistant):
    """Evidence-based ChromaDB RAG assistant with official Google Gen AI SDK."""

    def _compute_engine_result(
        self,
        patient: Optional[Patient],
        detected_condition: Optional[str],
        latest_assessment: Optional[Assessment],
    ) -> Optional[Dict[str, Any]]:
        """Step 5: Obtain deterministic probabilities directly from the Python inheritance engine."""
        if not patient:
            return None
        cond_key = detected_condition or patient.primary_condition_interest
        if not cond_key:
            return None
        try:
            # Use patient's recorded biological partner statuses for the relevant condition
            if latest_assessment and latest_assessment.condition_key == cond_key:
                mother_st = patient.carrier_status or "unknown"
                father_st = patient.partner_carrier_status or "unknown"
                return calculate_genetic_risk(cond_key, mother_st, father_st)
            if cond_key == patient.primary_condition_interest:
                return calculate_genetic_risk(
                    cond_key,
                    patient.carrier_status or "unknown",
                    patient.partner_carrier_status or "unknown",
                )
        except ValueError:
            return None
        return None

    def _synthesize_evidence_response(
        self,
        question: str,
        ctx: Dict[str, Any],
        chunks: List[Dict[str, Any]],
    ) -> str:
        q_lower = question.lower()
        sections: List[str] = []

        engine = ctx.get("engine_assessment")
        if "missing" in q_lower or "incomplete" in q_lower or "gap" in q_lower:
            gaps: List[str] = []
            if (ctx.get("patient_carrier_status") or "").lower() == "unknown":
                gaps.append("- Primary patient confirmed genetic/carrier test status is **Unknown**.")
            if (ctx.get("partner_carrier_status") or "").lower() == "unknown":
                gaps.append("- Partner confirmed genetic/carrier test status is **Unknown**.")
            if ctx.get("unknown_status_note"):
                gaps.append(f"- Documented gap: {ctx['unknown_status_note']}")
            if ctx.get("unknown_relative_relationships"):
                rels = ", ".join(ctx["unknown_relative_relationships"][:6])
                gaps.append(f"- Family tree nodes marked Unknown: {rels}.")
            if engine and engine.get("missing_information"):
                gaps.append(f"- Assessment engine flag: {engine['missing_information']}")
            if not gaps:
                gaps.append("- Core parental test statuses are present for the selected primary condition.")
            sections.append("### Missing Genetic Information Check\n" + "\n".join(gaps))
        elif engine:
            if engine.get("affected_probability") is not None:
                sections.append(
                    f"### Deterministic Inheritance Summary ({engine['condition_name']} — {engine['inheritance_pattern']})\n"
                    f"- **Recorded Genotypes:** Maternal `{engine['mother_genotype']}` × Paternal `{engine['father_genotype']}`\n"
                    f"- **Affected Probability:** {engine['affected_probability']:g}% per pregnancy\n"
                    f"- **Carrier Probability:** {engine['carrier_probability']:g}% per pregnancy\n"
                    f"- **Unaffected Non-Carrier Probability:** {engine['unaffected_non_carrier_probability']:g}% per pregnancy\n"
                    f"*(Values computed by the Python Mendelian engine; probabilities apply independently to each pregnancy.)*"
                )
            else:
                sections.append(
                    f"### Assessment Status ({engine['condition_name']})\n"
                    f"Status: **{engine.get('calculation_status', engine.get('status'))}**. "
                    f"{engine.get('missing_information') or 'Confirmed parental testing is required before numeric risk calculation.'}"
                )

        if chunks:
            excerpt_lines = []
            for c in chunks[:3]:
                raw_text = c["text"]
                body = raw_text.split("] ", 1)[1] if "] " in raw_text else raw_text
                excerpt_lines.append(
                    f"- **[{c['chunk_id']}] ({c['disease']} — {c['section_heading']}):** {body[:420]}"
                )
            sections.append("### Retrieved Medical Evidence (ChromaDB)\n" + "\n".join(excerpt_lines))

        sections.append(
            "### Screening Stage & Clinical Review Reminder\n"
            "- **Pre-conception carrier screening** assesses partners prior to pregnancy; **prenatal screening** estimates fetal risk during pregnancy; **prenatal diagnostic testing** (e.g., CVS or amniocentesis) confirms fetal genotype.\n"
            "- Family history alone does not confirm carrier status. All outputs require qualified clinical review."
        )
        return "\n\n".join(sections)

    def _generate_with_gemini(
        self, prompt: str, retrieved_chunks: List[Dict[str, Any]]
    ) -> Tuple[Optional[str], str, str]:
        """Step 7: Call Google Gen AI SDK with explicit handling for missing key, rate limits & API errors.

        Returns `(generated_text_or_none, model_name, status_reason)`.
        """
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        if not api_key:
            return None, model_name, "missing_api_key"

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)
            config = types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2,
                max_output_tokens=2048,
            )
            response = None
            last_exc: Optional[Exception] = None
            for attempt in range(2):
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=config,
                    )
                    break
                except Exception as exc:
                    last_exc = exc
                    err_name = type(exc).__name__.lower()
                    if attempt == 0 and ("servererror" in err_name or "503" in str(exc) or "500" in str(exc)):
                        time.sleep(1.5)
                        continue
                    raise
            if response is None and last_exc is not None:
                raise last_exc
            text = (getattr(response, "text", None) or "").strip()
            if not text:
                return None, model_name, "empty_response"

            valid_ids = [c["chunk_id"] for c in retrieved_chunks]
            if valid_ids and not any(cid in text for cid in valid_ids):
                text += "\n\nGrounded References: " + ", ".join(f"[{cid}]" for cid in valid_ids[:3])
            return text, model_name, "live_gemini_ok"
        except Exception as exc:
            logger.warning("Gemini API fallback triggered (%s)", type(exc).__name__)
            err_lower = str(exc).lower()
            if "429" in err_lower or "resource_exhausted" in err_lower or "quota" in err_lower or "rate" in err_lower:
                return None, model_name, "rate_limited"
            return None, model_name, "api_error"

    def answer_question(
        self,
        question: str,
        patient: Optional[Patient],
        family_members: List[FamilyMember],
        latest_assessment: Optional[Assessment],
    ) -> Dict[str, Any]:
        # Step 4 label (non-identifying)
        context_label = (
            f"De-identified clinical context for {patient.patient_code} (PII stripped before AI processing)"
            if patient
            else "General Clinical Reference Mode (No Patient Selected)"
        )

        # Step 2 & 3: Identify condition + retrieve ChromaDB medical evidence
        patient_cond = patient.primary_condition_interest if patient else None
        detected_condition = identify_condition(question, patient_condition=patient_cond)
        retrieval = retrieve_evidence(question=question, patient_condition=patient_cond, top_k=4)
        chunks = retrieval["chunks"]

        # Step 5: Obtain deterministic inheritance probabilities from the genetic engine
        engine_result = self._compute_engine_result(
            patient=patient,
            detected_condition=detected_condition,
            latest_assessment=latest_assessment,
        )

        # Step 4: Construct strictly non-identifying context
        deidentified_ctx = build_deidentified_patient_context(
            patient=patient,
            family_members=family_members,
            latest_assessment=latest_assessment,
            engine_result=engine_result,
        )

        # Insufficient evidence / out-of-domain handling
        if retrieval["insufficient_evidence"]:
            reason = retrieval["reason"]
            if reason == "out_of_domain":
                msg = (
                    "This question appears outside GenHealth's hereditary genetics & pre-conception "
                    "clinical decision-support scope. Please ask about supported hereditary disorders, "
                    "inheritance patterns, carrier status, missing genetic information, or screening options."
                )
            else:
                msg = (
                    "Insufficient verified medical evidence was retrieved from the knowledge base to "
                    "answer this question safely. Please consult a qualified clinical geneticist or "
                    "narrow your query to the supported hereditary conditions."
                )
            return {
                "answer": msg,
                "patient_context_used": context_label,
                "citations": [],
                "is_demo_mode": not bool(os.environ.get("GEMINI_API_KEY", "").strip()),
                "llm_connected": False,
                "rag_backend": "ChromaDB Semantic Retrieval (Insufficient Evidence Guardrail Triggered)",
                "clinical_notice": (
                    "Educational decision-support prototype. No PII transmitted. Outputs subject to clinical review."
                ),
            }

        # Step 6: Construct grounded prompt with untrusted-evidence delimiters
        prompt = build_rag_prompt(
            question=question,
            deidentified_context=deidentified_ctx,
            retrieved_chunks=chunks,
        )

        # Step 7: Attempt live Gemini generation; gracefully fall back on missing key/rate limit/error
        llm_answer, model_name, llm_status = self._generate_with_gemini(prompt, chunks)
        llm_connected = llm_answer is not None

        raw_answer = (
            llm_answer
            if llm_connected
            else self._synthesize_evidence_response(question, deidentified_ctx, chunks)
        )

        # Step 8: Validate inline citations, genetic probabilities, and medical safety phrasing
        chunk_ids = [c["chunk_id"] for c in chunks]
        validated_answer = sanitize_inline_citations(raw_answer, chunk_ids)
        validated_answer = validate_genetic_probabilities(
            validated_answer,
            engine_result=engine_result,
            retrieved_chunks=chunks,
        )
        validated_answer = sanitize_medical_output(validated_answer)

        citations = []
        seen_ids = set()
        for c in chunks:
            cid = c["chunk_id"]
            if cid not in seen_ids:
                seen_ids.add(cid)
                citations.append(
                    {
                        "id": cid,
                        "title": f"{c['source_title']} — {c['section_heading']}",
                        "source": c["disease"],
                        "year": "Public Domain (NIH/NLM)",
                        "summary": c["text"][:220] + "...",
                        "url": c["source_url"],
                    }
                )
        citations = verify_citations(citations)

        if llm_connected:
            backend_label = f"Live Gemini RAG ({model_name} + ChromaDB)"
        elif llm_status == "rate_limited":
            backend_label = "ChromaDB Retrieval + Deterministic Evidence Synthesis Fallback (Gemini API rate-limited)"
        elif llm_status == "api_error":
            backend_label = "ChromaDB Retrieval + Deterministic Evidence Synthesis Fallback (Gemini API error)"
        else:
            backend_label = "ChromaDB Retrieval + Deterministic Evidence Synthesis Fallback (GEMINI_API_KEY not set)"

        # Step 9: Return response to chatbot interface
        return {
            "answer": validated_answer,
            "patient_context_used": context_label,
            "citations": citations,
            "is_demo_mode": not llm_connected,
            "llm_connected": llm_connected,
            "rag_backend": backend_label,
            "clinical_notice": (
                "Educational decision-support prototype. Identifiable patient data is stripped prior to AI "
                "processing. Genetic probabilities come solely from the Python inheritance engine."
            ),
        }


DemoReferenceAssistant = RAGClinicalAssistant
