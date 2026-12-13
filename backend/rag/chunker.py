"""Phase 2: Section-aware hybrid medical document chunker.

Splits cleaned medical documents into context-preserving chunks without
mixing diseases or breaking inheritance rules/clinical caveats across
arbitrary character cuts.
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CLEANED_PATH = ROOT_DIR / "data" / "cleaned" / "medical_knowledge.json"
CHUNKS_PATH = ROOT_DIR / "data" / "processed" / "medical_chunks.jsonl"
CHUNKING_REPORT_PATH = ROOT_DIR / "docs" / "CHUNKING_REPORT.md"


def _split_sentences(text: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\(])", text.strip())
    return [s.strip() for s in sentences if s.strip()]


def chunk_section_text(text: str, max_chars: int = 900, overlap_sentences: int = 1) -> List[str]:
    """Chunk a single section at sentence boundaries with overlap."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]

    sentences = _split_sentences(text)
    if len(sentences) <= 1:
        # Hard fallback on word boundaries if single giant sentence
        words = text.split()
        chunks: List[str] = []
        current: List[str] = []
        for word in words:
            if sum(len(w) + 1 for w in current) + len(word) > max_chars and current:
                chunks.append(" ".join(current))
                current = current[-15:] if len(current) > 15 else []
            current.append(word)
        if current:
            chunks.append(" ".join(current))
        return chunks

    chunks = []
    current_sents: List[str] = []
    for sent in sentences:
        candidate = " ".join(current_sents + [sent])
        if len(candidate) > max_chars and current_sents:
            chunks.append(" ".join(current_sents))
            current_sents = current_sents[-overlap_sentences:] if overlap_sentences > 0 else []
        current_sents.append(sent)
    if current_sents:
        chunks.append(" ".join(current_sents))
    return chunks


def build_chunks(max_chars: int = 900, overlap_sentences: int = 1) -> Dict[str, Any]:
    """Generate validated medical chunks with full source provenance."""
    if not CLEANED_PATH.exists():
        raise FileNotFoundError(f"Cleaned medical knowledge not found: {CLEANED_PATH}")

    docs = json.loads(CLEANED_PATH.read_text(encoding="utf-8"))
    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)

    all_chunks: List[Dict[str, Any]] = []
    per_disease_counts: Dict[str, int] = {}

    for doc in docs:
        doc_id = doc["document_id"]
        disease = doc["disease"]
        condition_key = doc["condition_key"]
        gene = doc["gene"]
        inheritance = doc["inheritance_pattern"]
        source_title = doc["source_title"]
        source_url = doc["source_url"]
        license_info = doc["license"]

        chunk_counter = 0
        for section_heading, section_text in doc.get("sections", {}).items():
            sub_texts = chunk_section_text(
                section_text, max_chars=max_chars, overlap_sentences=overlap_sentences
            )
            for idx, sub_text in enumerate(sub_texts):
                chunk_counter += 1
                chunk_id = f"{doc_id}__C{chunk_counter:03d}"
                contextual_text = (
                    f"[{disease} | Gene: {gene} | Inheritance: {inheritance} | "
                    f"Section: {section_heading}] {sub_text}"
                )
                chunk_obj = {
                    "chunk_id": chunk_id,
                    "document_id": doc_id,
                    "condition_key": condition_key,
                    "disease": disease,
                    "gene": gene,
                    "inheritance_pattern": inheritance,
                    "section_heading": section_heading,
                    "source_title": source_title,
                    "source_url": source_url,
                    "license": license_info,
                    "page_or_section": f"{section_heading} (part {idx + 1}/{len(sub_texts)})",
                    "text": contextual_text,
                }
                all_chunks.append(chunk_obj)
                per_disease_counts[disease] = per_disease_counts.get(disease, 0) + 1

    with CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    lengths = [len(c["text"]) for c in all_chunks]
    avg_len = round(sum(lengths) / len(lengths), 1) if lengths else 0

    samples = []
    seen_diseases = set()
    for c in all_chunks:
        if c["disease"] not in seen_diseases:
            samples.append(c)
            seen_diseases.add(c["disease"])

    sample_md = "\n".join(
        f"### Sample {i + 1}: `{s['chunk_id']}` ({s['disease']} — {s['section_heading']})\n"
        f"- **Source:** [{s['source_title']}]({s['source_url']})\n"
        f"- **Text:** {s['text'][:320]}...\n"
        for i, s in enumerate(samples[:6])
    )

    report_md = f"""# Phase 2: Medical Knowledge Chunking Report

- **Strategy:** Section-aware hybrid chunking with sentence-boundary splitting and 1-sentence overlap (`max_chars={max_chars}`).
- **Source Documents:** {len(docs)}
- **Total Chunks Generated:** {len(all_chunks)}
- **Chunk Length Range:** min={min(lengths) if lengths else 0} chars, max={max(lengths) if lengths else 0} chars, avg={avg_len} chars
- **Chunks per Disease:** {json.dumps(per_disease_counts, indent=2)}
- **Provenance Validation:** 100% of chunks carry `chunk_id`, `document_id`, `disease`, `gene`, `inheritance_pattern`, `section_heading`, `source_title`, `source_url`, and `page_or_section`.

## Sample Chunks
{sample_md}
"""
    CHUNKING_REPORT_PATH.write_text(report_md, encoding="utf-8")
    return {
        "total_chunks": len(all_chunks),
        "avg_chars": avg_len,
        "per_disease_counts": per_disease_counts,
        "chunks_path": str(CHUNKS_PATH),
    }


if __name__ == "__main__":
    print(json.dumps(build_chunks(), indent=2))
