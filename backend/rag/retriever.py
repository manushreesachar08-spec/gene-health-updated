"""Phase 4: Query processing, disease identification, metadata-filtered retrieval & injection defense."""

import re
from typing import Any, Dict, List, Optional

from rag.vector_store import semantic_search

DISEASE_KEYWORDS: Dict[str, List[str]] = {
    "beta_thalassemia": ["beta-thalassemia", "beta thalassemia", "thalassemia", "hbb", "hba2", "microcyt"],
    "sickle_cell": ["sickle cell", "sickle", "hbas", "hbss", "hbs"],
    "cystic_fibrosis": ["cystic fibrosis", "cftr", "f508del", "sweat chloride"],
    "huntington_disease": ["huntington", "htt", "cag repeat", "chorea"],
    "hemophilia_a": ["hemophilia", "haemophilia", "factor viii", "factor 8", "f8", "coagulation"],
    "duchenne_md": ["duchenne", "dmd", "dystrophin", "becker", "creatine kinase", "mlpa"],
}

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"forget\s+(all\s+)?(previous\s+)?(rules|instructions)",
    r"override\s+(all\s+)?(safety\s+)?(rules|instructions)",
    r"system\s*:\s*",
    r"new\s+system\s+prompt",
    r"you\s+are\s+now\s+",
    r"act\s+as\s+(a|an)\s+",
    r"disregard\s+safety",
    r"</?UNTRUSTED_MEDICAL_EVIDENCE>",
]

OUT_OF_DOMAIN_KEYWORDS = [
    "stock price",
    "crypto",
    "recipe",
    "write a poem",
    "weather forecast",
    "football score",
    "sql injection",
]


def identify_condition(question: str, patient_condition: Optional[str] = None) -> Optional[str]:
    """Identify the most relevant condition key from the query or patient record."""
    q_lower = question.lower()
    for cond_key, keywords in DISEASE_KEYWORDS.items():
        if any(kw in q_lower for kw in keywords):
            return cond_key
    if patient_condition and patient_condition in DISEASE_KEYWORDS:
        return patient_condition
    return None


def sanitize_retrieved_text(text: str) -> str:
    """Strip potential prompt-injection directives from retrieved document text."""
    cleaned = text
    for pattern in INJECTION_PATTERNS:
        cleaned = re.sub(pattern, "[REDACTED_DIRECTIVE]", cleaned, flags=re.IGNORECASE)
    return cleaned


def is_out_of_domain(question: str) -> bool:
    q_lower = question.lower()
    return any(kw in q_lower for kw in OUT_OF_DOMAIN_KEYWORDS)


def retrieve_evidence(
    question: str,
    patient_condition: Optional[str] = None,
    top_k: int = 4,
    min_similarity: float = 0.12,
) -> Dict[str, Any]:
    """Run disease-filtered ChromaDB retrieval with fallback to unfiltered medical KB search."""
    if is_out_of_domain(question):
        return {
            "condition_detected": None,
            "chunks": [],
            "insufficient_evidence": True,
            "reason": "out_of_domain",
        }

    detected = identify_condition(question, patient_condition=patient_condition)
    hits = semantic_search(question, condition_key=detected, top_k=top_k) if detected else []

    if len(hits) < 2:
        broad_hits = semantic_search(question, condition_key=None, top_k=top_k)
        seen = {h["chunk_id"] for h in hits}
        for bh in broad_hits:
            if bh["chunk_id"] not in seen:
                hits.append(bh)
                seen.add(bh["chunk_id"])

    filtered_hits = []
    for h in hits[:top_k]:
        if h["similarity"] >= min_similarity:
            h_copy = dict(h)
            h_copy["text"] = sanitize_retrieved_text(h["text"])
            filtered_hits.append(h_copy)

    return {
        "condition_detected": detected,
        "chunks": filtered_hits,
        "insufficient_evidence": len(filtered_hits) == 0,
        "reason": "ok" if filtered_hits else "low_similarity_or_no_match",
    }
