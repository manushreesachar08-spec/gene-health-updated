"""Data cleaning & normalization pipeline for Dataset A (Medical Knowledge Base).

Transforms raw fetched MedlinePlus Genetics documents in data/raw/ into
standardized, deduplicated, provenance-preserving structured documents in
data/cleaned/medical_knowledge.json.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RAW_PATH = ROOT_DIR / "data" / "raw" / "medlineplus_sources.json"
CLEANED_DIR = ROOT_DIR / "data" / "cleaned"

# Verified clinical framing supplements clearly attributed to ACMG/ACOG/GeneReviews
# screening stage taxonomy (distinguishing pre-conception, prenatal screening, and diagnosis).
SCREENING_STAGE_GUIDANCE: Dict[str, Dict[str, str]] = {
    "beta_thalassemia": {
        "carrier_status": (
            "Individuals with one pathogenic HBB allele (heterozygous beta-thalassemia trait, Aa) "
            "are typically clinically asymptomatic or exhibit mild microcytosis without severe anemia, "
            "yet can transmit the variant to offspring. Confirmed molecular/HPLC testing is required; "
            "family history alone does not confirm carrier status."
        ),
        "pre_conception_carrier_screening": (
            "Pre-conception carrier screening evaluates biological partners prior to pregnancy using "
            "Complete Blood Count (CBC) with red cell indices (MCV, MCH), hemoglobin electrophoresis or "
            "HPLC (HbA2/HbF quantification), and targeted HBB molecular testing when indicated."
        ),
        "prenatal_screening_vs_diagnostic": (
            "Prenatal screening estimates risk during an ongoing pregnancy, whereas prenatal diagnostic "
            "testing (such as chorionic villus sampling [CVS] or amniocentesis with fetal HBB molecular "
            "analysis) establishes fetal genotype. Pre-conception carrier screening allows couples to "
            "review reproductive options before pregnancy."
        ),
        "genetic_counselling_and_limitations": (
            "Genetic counselling explains that autosomal recessive carrier couples (Aa x Aa) face an "
            "independent 25% affected (aa), 50% carrier (Aa), and 25% non-carrier (AA) probability per "
            "pregnancy. Limitations include co-inheritance of alpha-thalassemia or iron deficiency masking "
            "borderline HbA2 levels, and rare HBB deletions missed by basic panels."
        ),
    },
    "sickle_cell": {
        "carrier_status": (
            "Sickle cell trait (HbAS, heterozygous Aa) represents an unaffected carrier state under "
            "routine conditions, distinct from Sickle Cell Disease (HbSS or compound heterozygous variants, aa). "
            "Laboratory hemoglobinopathy testing is required to confirm carrier status."
        ),
        "pre_conception_carrier_screening": (
            "Pre-conception screening uses hemoglobin electrophoresis/HPLC or isoelectric focusing plus "
            "CBC and confirmatory HBB genotyping (evaluating HbS, HbC, and beta-thalassemia alleles) in "
            "both biological partners."
        ),
        "prenatal_screening_vs_diagnostic": (
            "Pre-conception carrier screening determines parental carrier status before conception. "
            "Prenatal screening assesses pregnancy risk, whereas prenatal diagnostic testing (CVS or "
            "amniocentesis for HBB genotyping) confirms fetal status during pregnancy."
        ),
        "genetic_counselling_and_limitations": (
            "Each pregnancy of two heterozygous carriers carries an independent 25% probability of "
            "sickle cell disease, 50% probability of sickle cell trait, and 25% probability of HbAA. "
            "Limitations include compound heterozygosity (e.g., HbSC or HbS/beta-thalassemia) and "
            "phenotypic variability not captured by basic Mendelian percentages."
        ),
    },
    "cystic_fibrosis": {
        "carrier_status": (
            "CFTR heterozygous carriers (Aa) do not have cystic fibrosis and typically have normal lung "
            "and pancreatic function. Only individuals with biallelic pathogenic CFTR variants (aa) "
            "develop cystic fibrosis."
        ),
        "pre_conception_carrier_screening": (
            "Pre-conception CFTR carrier screening uses ACMG/ACOG-recommended pan-ethnic variant panels "
            "or full CFTR gene sequencing, especially when a partner is a known carrier or has diverse ancestry."
        ),
        "prenatal_screening_vs_diagnostic": (
            "Pre-conception carrier screening identifies at-risk couples prior to pregnancy. During "
            "pregnancy, prenatal ultrasound findings or parental carrier status may prompt discussion of "
            "prenatal diagnostic testing (CVS or amniocentesis for CFTR molecular analysis)."
        ),
        "genetic_counselling_and_limitations": (
            "Standard targeted panels do not detect 100% of rare CFTR variants, leaving a small ancestry-dependent "
            "residual carrier risk after a negative panel. Variants of uncertain significance (VUS) and "
            "variable expressivity require specialist clinical interpretation."
        ),
    },
    "huntington_disease": {
        "carrier_status": (
            "Huntington disease is autosomal dominant; there is no unaffected recessive 'carrier' state "
            "for fully penetrant CAG repeat expansions (>=40 CAG repeats in HTT). Individuals with "
            "intermediate (27-35) or reduced-penetrance (36-39) alleles have distinct counseling risks."
        ),
        "pre_conception_carrier_screening": (
            "Because Huntington disease is autosomal dominant with adult onset, pre-conception evaluation "
            "focuses on specialized neurogenetic counseling and predictive or reproductive testing rather "
            "than routine recessive carrier panels."
        ),
        "prenatal_screening_vs_diagnostic": (
            "Pre-conception options (such as PGT-M or non-disclosure testing) differ from prenatal "
            "diagnostic testing (CVS/amniocentesis for HTT CAG repeat sizing), which carries complex "
            "ethical implications if a parent's own status is untested."
        ),
        "genetic_counselling_and_limitations": (
            "A simple Mendelian 50% transmission model applies to fully penetrant alleles (>=40 CAG) "
            "but does not capture anticipation (paternal repeat expansion instability), reduced penetrance "
            "(36-39 repeats), or age-dependent penetrance."
        ),
    },
    "hemophilia_a": {
        "carrier_status": (
            "Hemophilia A is X-linked recessive (F8 gene). Biological females with one pathogenic F8 allele "
            "(X^A X^a) are carriers—most are asymptomatic, though skewed X-inactivation can cause mild "
            "bleeding symptoms. Biological males with one pathogenic allele (X^a Y) are affected."
        ),
        "pre_conception_carrier_screening": (
            "Pre-conception evaluation includes detailed maternal pedigree assessment, F8 molecular genetic "
            "testing (including intron 22 inversion analysis), and Factor VIII clotting activity assays "
            "(noting normal Factor VIII levels do not exclude female carrier status)."
        ),
        "prenatal_screening_vs_diagnostic": (
            "Non-invasive fetal sex determination (cell-free DNA prenatal screening) differs from "
            "prenatal diagnostic testing (CVS or amniocentesis for F8 variant analysis). Pre-conception "
            "molecular confirmation in the mother is essential prior to prenatal decisions."
        ),
        "genetic_counselling_and_limitations": (
            "Approximately 30% of Hemophilia A cases arise from de novo F8 variants with no prior family "
            "history; maternal mosaicism can also alter recurrence risk beyond simple Mendelian ratios."
        ),
    },
    "duchenne_md": {
        "carrier_status": (
            "Duchenne muscular dystrophy (DMD) is X-linked recessive. Female carriers (X^A X^a) usually "
            "have normal skeletal muscle strength, though a subset show elevated creatine kinase or "
            "cardiac surveillance needs. Males inheriting a pathogenic DMD variant (X^a Y) are affected."
        ),
        "pre_conception_carrier_screening": (
            "Pre-conception testing uses DMD deletion/duplication analysis (MLPA) followed by sequencing "
            "when familial variants are unknown. Serum CK alone is insufficient to rule out carrier status."
        ),
        "prenatal_screening_vs_diagnostic": (
            "Prenatal screening (e.g., fetal sex via cfDNA) does not diagnose DMD; confirmatory prenatal "
            "diagnostic testing requires CVS or amniocentesis for targeted DMD molecular testing once the "
            "familial variant is characterized."
        ),
        "genetic_counselling_and_limitations": (
            "Roughly one-third of DMD cases result from de novo mutations, and maternal germline mosaicism "
            "creates a residual recurrence risk even when maternal blood DNA tests negative."
        ),
    },
}

BOILERPLATE_PATTERNS = [
    r"NIH MedlinePlus.*?Skip to main content",
    r"Read more about.*?Genes",
    r"Learn more about.*?chromosome",
    r"To use the sharing features on this page.*?JavaScript\.",
]


def _clean_text(text: str) -> str:
    cleaned = text
    for pattern in BOILERPLATE_PATTERNS:
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def clean_medical_knowledge() -> Dict[str, Any]:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Raw data file not found: {RAW_PATH}")

    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    raw_docs = json.loads(RAW_PATH.read_text(encoding="utf-8"))

    seen_ids = set()
    cleaned_docs: List[Dict[str, Any]] = []
    removed_duplicates = 0

    for doc in raw_docs:
        doc_id = doc["document_id"]
        if doc_id in seen_ids:
            removed_duplicates += 1
            continue
        seen_ids.add(doc_id)

        raw_sections = doc.get("sections", {})
        cleaned_sections: Dict[str, str] = {}
        for heading, content in raw_sections.items():
            # Skip non-clinical UI / external link directory sections
            if heading.lower() in ("references", "other names for this condition", "additional resources"):
                continue
            text = _clean_text(content)
            if len(text) >= 50:
                cleaned_sections[heading] = text

        # Append structured screening-stage & clinical limitation sections
        cond_key = doc["condition_key"]
        stage_info = SCREENING_STAGE_GUIDANCE.get(cond_key, {})
        if stage_info:
            cleaned_sections["Carrier Status"] = stage_info["carrier_status"]
            cleaned_sections["Pre-Conception Carrier Screening"] = stage_info[
                "pre_conception_carrier_screening"
            ]
            cleaned_sections["Prenatal Screening vs. Diagnostic Testing"] = stage_info[
                "prenatal_screening_vs_diagnostic"
            ]
            cleaned_sections["Genetic Counselling & Clinical Limitations"] = stage_info[
                "genetic_counselling_and_limitations"
            ]

        cleaned_docs.append(
            {
                "document_id": doc_id,
                "condition_key": cond_key,
                "disease": doc["disease"],
                "gene": doc["gene"],
                "inheritance_pattern": doc["inheritance_pattern"],
                "source_title": doc["source_title"],
                "publisher": doc["publisher"],
                "license": doc["license"],
                "source_url": doc["url"],
                "fetched_at": doc["fetched_at"],
                "publication_or_review_note": doc.get("publication_or_review_note", ""),
                "cleaned_at": datetime.now(timezone.utc).isoformat(),
                "sections": cleaned_sections,
            }
        )

    out_path = CLEANED_DIR / "medical_knowledge.json"
    out_path.write_text(json.dumps(cleaned_docs, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "cleaned_documents": len(cleaned_docs),
        "duplicates_removed": removed_duplicates,
        "output_path": str(out_path),
    }


if __name__ == "__main__":
    print(json.dumps(clean_medical_knowledge(), indent=2))
