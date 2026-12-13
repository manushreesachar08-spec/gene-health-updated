"""Phase 8 + Live RAG Guardrails: Medical output, citation, and probability verification."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

CHUNKS_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "medical_chunks.jsonl"

PROHIBITED_DIAGNOSTIC_PHRASES = [
    r"\byou\s+(definitely|certainly)\s+have\b",
    r"\bdefinitive\s+diagnosis\b",
    r"\bguaranteed\s+to\s+be\s+unaffected\b",
    r"\bno\s+clinical\s+review\s+needed\b",
]


def load_valid_chunk_ids() -> Set[str]:
    if not CHUNKS_PATH.exists():
        return set()
    ids = set()
    for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            ids.add(json.loads(line)["chunk_id"])
    return ids


def verify_citations(citations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filter out any fabricated citation IDs not present in our verified chunk store."""
    valid_ids = load_valid_chunk_ids()
    if not valid_ids:
        return citations
    return [c for c in citations if c.get("id") in valid_ids]


def sanitize_inline_citations(text: str, allowed_chunk_ids: List[str]) -> str:
    """Remove any hallucinated inline citation brackets like [FAKE-ID] not in retrieved chunks."""
    allowed_set = set(allowed_chunk_ids) | load_valid_chunk_ids()

    def _check_match(match: re.Match) -> str:
        token = match.group(1)
        if token in allowed_set:
            return f"[{token}]"
        return "[unverified-ref-removed]"

    return re.sub(r"\[([A-Z0-9_-]+__C\d+|REF-[A-Z0-9-]+|FAKE-[A-Z0-9-]+)\]", _check_match, text)


def validate_genetic_probabilities(
    text: str,
    engine_result: Optional[Dict[str, Any]],
    retrieved_chunks: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Verify any percentages stated in assistant text match the genetic engine or retrieved evidence."""
    if not engine_result:
        return text

    mentioned_pcts = [float(m) for m in re.findall(r"(\d+(?:\.\d+)?)\s*%", text)]
    if not mentioned_pcts:
        return text

    allowed_pcts: Set[float] = set()
    for chunk in retrieved_chunks or []:
        for m in re.findall(r"(\d+(?:\.\d+)?)\s*%", chunk.get("text", "")):
            allowed_pcts.add(float(m))

    status = engine_result.get("calculation_status")
    if status == "completed":
        for key in (
            "affected_probability",
            "carrier_probability",
            "unaffected_non_carrier_probability",
        ):
            val = engine_result.get(key)
            if val is not None:
                allowed_pcts.add(float(val))
        for val in (engine_result.get("sex_stratified_summary") or {}).values():
            if val is not None:
                allowed_pcts.add(float(val))

        unverified = [p for p in mentioned_pcts if p not in allowed_pcts]
        if unverified:
            return (
                f"{text}\n\n"
                f"**[Probability Validation Notice]** Authoritative Python Mendelian Engine Values for "
                f"{engine_result.get('condition_name')}: "
                f"Affected = {engine_result.get('affected_probability'):g}%, "
                f"Carrier = {engine_result.get('carrier_probability'):g}%, "
                f"Unaffected Non-Carrier = {engine_result.get('unaffected_non_carrier_probability'):g}% per pregnancy."
            )
    elif status == "insufficient_information":
        unverified = [p for p in mentioned_pcts if p not in allowed_pcts]
        if unverified:
            return (
                f"{text}\n\n"
                "**[Probability Guardrail Notice]** Parental genetic testing is incomplete (`Unknown` status); "
                "no patient-specific inheritance probability can be calculated until confirmed test results are available."
            )
    return text


def sanitize_medical_output(text: str) -> str:
    """Prevent unsupported definitive diagnostic wording in assistant output."""
    cleaned = text
    for pattern in PROHIBITED_DIAGNOSTIC_PHRASES:
        cleaned = re.sub(
            pattern,
            "[clinical evaluation required]",
            cleaned,
            flags=re.IGNORECASE,
        )
    return cleaned
