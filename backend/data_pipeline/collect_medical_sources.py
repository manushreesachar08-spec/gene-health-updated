"""Data collection script for Phase 1 Dataset A (Medical Knowledge Base).

Fetches publicly accessible, U.S. government public-domain medical pages from
NIH/NLM MedlinePlus Genetics and verifies reference URLs from NCBI GeneReviews,
ClinVar, ACMG, and gnomAD. Saves raw fetched payloads and provenance metadata
into data/raw/ and data/metadata/.
"""

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_RAW = ROOT_DIR / "data" / "raw"
DATA_META = ROOT_DIR / "data" / "metadata"

MEDLINEPLUS_TARGETS: List[Dict[str, str]] = [
    {
        "document_id": "MP-BETA-THAL",
        "condition_key": "beta_thalassemia",
        "disease": "Beta-Thalassemia",
        "gene": "HBB",
        "inheritance_pattern": "Autosomal Recessive",
        "url": "https://medlineplus.gov/genetics/condition/beta-thalassemia/",
        "source_title": "MedlinePlus Genetics: Beta thalassemia",
        "publisher": "U.S. National Library of Medicine (NIH)",
        "license": "Public Domain (U.S. Government / NLM MedlinePlus)",
    },
    {
        "document_id": "MP-SICKLE-CELL",
        "condition_key": "sickle_cell",
        "disease": "Sickle Cell Disease",
        "gene": "HBB",
        "inheritance_pattern": "Autosomal Recessive",
        "url": "https://medlineplus.gov/genetics/condition/sickle-cell-disease/",
        "source_title": "MedlinePlus Genetics: Sickle cell disease",
        "publisher": "U.S. National Library of Medicine (NIH)",
        "license": "Public Domain (U.S. Government / NLM MedlinePlus)",
    },
    {
        "document_id": "MP-CYSTIC-FIBROSIS",
        "condition_key": "cystic_fibrosis",
        "disease": "Cystic Fibrosis",
        "gene": "CFTR",
        "inheritance_pattern": "Autosomal Recessive",
        "url": "https://medlineplus.gov/genetics/condition/cystic-fibrosis/",
        "source_title": "MedlinePlus Genetics: Cystic fibrosis",
        "publisher": "U.S. National Library of Medicine (NIH)",
        "license": "Public Domain (U.S. Government / NLM MedlinePlus)",
    },
    {
        "document_id": "MP-HUNTINGTON",
        "condition_key": "huntington_disease",
        "disease": "Huntington Disease",
        "gene": "HTT",
        "inheritance_pattern": "Autosomal Dominant",
        "url": "https://medlineplus.gov/genetics/condition/huntington-disease/",
        "source_title": "MedlinePlus Genetics: Huntington disease",
        "publisher": "U.S. National Library of Medicine (NIH)",
        "license": "Public Domain (U.S. Government / NLM MedlinePlus)",
    },
    {
        "document_id": "MP-HEMOPHILIA-A",
        "condition_key": "hemophilia_a",
        "disease": "Hemophilia A",
        "gene": "F8",
        "inheritance_pattern": "X-Linked Recessive",
        "url": "https://medlineplus.gov/genetics/condition/hemophilia/",
        "source_title": "MedlinePlus Genetics: Hemophilia",
        "publisher": "U.S. National Library of Medicine (NIH)",
        "license": "Public Domain (U.S. Government / NLM MedlinePlus)",
    },
    {
        "document_id": "MP-DMD",
        "condition_key": "duchenne_md",
        "disease": "Duchenne Muscular Dystrophy",
        "gene": "DMD",
        "inheritance_pattern": "X-Linked Recessive",
        "url": "https://medlineplus.gov/genetics/condition/duchenne-and-becker-muscular-dystrophy/",
        "source_title": "MedlinePlus Genetics: Duchenne and Becker muscular dystrophy",
        "publisher": "U.S. National Library of Medicine (NIH)",
        "license": "Public Domain (U.S. Government / NLM MedlinePlus)",
    },
]

SUPPLEMENTAL_AUTHORITY_REFS: List[Dict[str, str]] = [
    {
        "ref_id": "GR-BETA-THAL",
        "condition_key": "beta_thalassemia",
        "source_title": "Beta-Thalassemia — GeneReviews (NCBI Bookshelf NBK1426)",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK1426/",
        "license": "NCBI Bookshelf Open Access / Educational Citation",
    },
    {
        "ref_id": "GR-SICKLE-CELL",
        "condition_key": "sickle_cell",
        "source_title": "Sickle Cell Disease — GeneReviews (NCBI Bookshelf NBK1377)",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK1377/",
        "license": "NCBI Bookshelf Open Access / Educational Citation",
    },
    {
        "ref_id": "GR-CF",
        "condition_key": "cystic_fibrosis",
        "source_title": "Cystic Fibrosis — GeneReviews (NCBI Bookshelf NBK1250)",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK1250/",
        "license": "NCBI Bookshelf Open Access / Educational Citation",
    },
    {
        "ref_id": "GR-HD",
        "condition_key": "huntington_disease",
        "source_title": "Huntington Disease — GeneReviews (NCBI Bookshelf NBK1305)",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK1305/",
        "license": "NCBI Bookshelf Open Access / Educational Citation",
    },
    {
        "ref_id": "GR-HEMA",
        "condition_key": "hemophilia_a",
        "source_title": "Hemophilia A — GeneReviews (NCBI Bookshelf NBK1404)",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK1404/",
        "license": "NCBI Bookshelf Open Access / Educational Citation",
    },
    {
        "ref_id": "GR-DMD",
        "condition_key": "duchenne_md",
        "source_title": "Dystrophinopathies — GeneReviews (NCBI Bookshelf NBK1119)",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK1119/",
        "license": "NCBI Bookshelf Open Access / Educational Citation",
    },
    {
        "ref_id": "CLINVAR-HOME",
        "condition_key": "all",
        "source_title": "NCBI ClinVar — Clinical Variant Interpretation Database",
        "publisher": "NCBI / NIH",
        "url": "https://www.ncbi.nlm.nih.gov/clinvar/",
        "license": "Public Domain (U.S. Government / NCBI)",
    },
    {
        "ref_id": "ACMG-CARRIER-2021",
        "condition_key": "all",
        "source_title": "ACMG Practice Resource: Screening for Autosomal Recessive and X-Linked Conditions During Pregnancy and Preconception (2021)",
        "publisher": "American College of Medical Genetics and Genomics",
        "url": "https://www.gimjournal.org/article/S1098-3600(21)05079-4/fulltext",
        "license": "Published Clinical Practice Guideline (Citation Metadata)",
    },
    {
        "ref_id": "GNOMAD-HOME",
        "condition_key": "all",
        "source_title": "gnomAD — Genome Aggregation Database (Population Allele Frequencies)",
        "publisher": "Broad Institute",
        "url": "https://gnomad.broadinstitute.org/",
        "license": "CC0 1.0 / Open Data",
    },
]


def _extract_medlineplus_sections(raw_html: str) -> Dict[str, str]:
    """Extract clean section headings and paragraphs from MedlinePlus Genetics HTML."""
    sections: Dict[str, str] = {}
    # Match <section> blocks with <h2> headings on MedlinePlus Genetics pages
    pattern = re.compile(
        r"<section[^>]*>.*?<h2[^>]*>(.*?)</h2>(.*?)</section>",
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(raw_html):
        heading = html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()
        body_html = match.group(2)
        body_html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body_html, flags=re.DOTALL | re.IGNORECASE)
        body_text = html.unescape(re.sub(r"<[^>]+>", " ", body_html))
        body_text = re.sub(r"\s+", " ", body_text).strip()
        if heading and len(body_text) > 40:
            sections[heading] = body_text

    # Fallback: capture main article text if section tags differ
    if not sections:
        clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
        text = html.unescape(re.sub(r"<[^>]+>", " ", clean))
        text = re.sub(r"\s+", " ", text).strip()
        sections["Summary"] = text[:6000]
    return sections


def collect_all() -> Dict[str, Any]:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    DATA_META.mkdir(parents=True, exist_ok=True)

    fetched_docs: List[Dict[str, Any]] = []
    registry_entries: List[Dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    headers = {"User-Agent": "GeneBridgeAI-AcademicPrototype/1.0 (Educational Research)"}
    with httpx.Client(timeout=20.0, follow_redirects=True, headers=headers) as client:
        for target in MEDLINEPLUS_TARGETS:
            resp = client.get(target["url"])
            resp.raise_for_status()
            sections = _extract_medlineplus_sections(resp.text)
            last_updated = ""
            m_date = re.search(r"(Last updated|Reviewed)[^<]{0,60}", resp.text, re.IGNORECASE)
            if m_date:
                last_updated = re.sub(r"\s+", " ", html.unescape(m_date.group(0))).strip()

            doc_record = {
                **target,
                "fetched_at": now_iso,
                "http_status": resp.status_code,
                "publication_or_review_note": last_updated or "See source URL",
                "sections": sections,
            }
            fetched_docs.append(doc_record)
            registry_entries.append(
                {
                    "id": target["document_id"],
                    "condition_key": target["condition_key"],
                    "title": target["source_title"],
                    "publisher": target["publisher"],
                    "url": target["url"],
                    "license": target["license"],
                    "http_status": resp.status_code,
                    "accessible": resp.status_code == 200,
                    "fetched_at": now_iso,
                    "sections_extracted": list(sections.keys()),
                }
            )

        for ref in SUPPLEMENTAL_AUTHORITY_REFS:
            status_code = None
            accessible = False
            try:
                r = client.get(ref["url"])
                status_code = r.status_code
                accessible = r.status_code < 400
            except Exception:
                status_code = 0
                accessible = False
            registry_entries.append(
                {
                    "id": ref["ref_id"],
                    "condition_key": ref["condition_key"],
                    "title": ref["source_title"],
                    "publisher": ref["publisher"],
                    "url": ref["url"],
                    "license": ref["license"],
                    "http_status": status_code,
                    "accessible": accessible,
                    "fetched_at": now_iso,
                    "sections_extracted": ["External Reference Verification"],
                }
            )

    raw_path = DATA_RAW / "medlineplus_sources.json"
    raw_path.write_text(json.dumps(fetched_docs, indent=2, ensure_ascii=False), encoding="utf-8")

    registry_path = DATA_META / "medical_source_registry.json"
    registry_path.write_text(json.dumps(registry_entries, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "medlineplus_documents_fetched": len(fetched_docs),
        "total_registry_entries": len(registry_entries),
        "raw_path": str(raw_path),
        "registry_path": str(registry_path),
    }


if __name__ == "__main__":
    summary = collect_all()
    print(json.dumps(summary, indent=2))
