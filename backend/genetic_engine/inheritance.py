"""Mendelian inheritance risk calculation engine for GeneBridge AI.

Supports independently validated calculations for:
1. Autosomal Recessive (Beta-Thalassemia, Sickle Cell Disease, Cystic Fibrosis)
2. Autosomal Dominant (Huntington Disease)
3. X-Linked Recessive (Hemophilia A, Duchenne Muscular Dystrophy)

Enforces strict missing-information guardrails, sex/model separation, and
non-inference from family history.
"""

from typing import Any, Dict, List, Optional, Tuple


EDUCATIONAL_DISCLAIMER = (
    "Educational decision-support prototype. Not a diagnostic system. "
    "All risk estimates require review by a qualified clinical geneticist or physician."
)

PER_PREGNANCY_STATEMENT = (
    "Probabilities apply independently to each pregnancy under the stated Mendelian "
    "single-gene inheritance model (past pregnancy outcomes do not alter the probability "
    "for subsequent pregnancies)."
)

FAMILY_HISTORY_NOTE = (
    "Family medical history alone does NOT establish or prove carrier or genetic status. "
    "Molecular or biochemical testing of both biological parents is required "
    "before calculating hereditary transmission probabilities."
)

CONDITION_CATALOG: Dict[str, Dict[str, Any]] = {
    "beta_thalassemia": {
        "condition_key": "beta_thalassemia",
        "condition_name": "Beta-Thalassemia",
        "gene": "HBB",
        "inheritance_pattern": "Autosomal Recessive",
        "supported_in_mvp": True,
        "description": (
            "Inherited hemoglobinopathy caused by reduced or absent beta-globin chain "
            "synthesis due to biallelic pathogenic variants in the HBB gene."
        ),
        "screening_options": [
            "Pre-Conception Carrier Screening: Complete Blood Count (CBC) with MCV/MCH and Hemoglobin HPLC/electrophoresis for both partners",
            "Pre-Conception Molecular Testing: Targeted HBB sequencing / deletion analysis",
            "Prenatal Screening vs. Diagnostic Testing: Distinguish non-invasive pregnancy risk screening from prenatal diagnostic testing (CVS or amniocentesis)",
            "Pre-conception genetic counseling to review reproductive options",
        ],
        "condition_limitations": [
            "Co-existing iron deficiency or alpha-thalassemia trait can mask borderline HbA2 elevation on HPLC.",
            "Rare HBB cluster deletions may require MLPA or gap-PCR beyond standard sequencing.",
        ],
    },
    "sickle_cell": {
        "condition_key": "sickle_cell",
        "condition_name": "Sickle Cell Disease",
        "gene": "HBB",
        "inheritance_pattern": "Autosomal Recessive",
        "supported_in_mvp": True,
        "description": (
            "Autosomal recessive hemoglobin disorder caused by homozygous HbS or compound "
            "heterozygous pathogenic variants in the HBB gene."
        ),
        "screening_options": [
            "Pre-Conception Carrier Screening: Hemoglobin electrophoresis / HPLC or isoelectric focusing for both partners",
            "Pre-Conception Molecular Testing: Confirmatory HBB genotyping (HbS, HbC, beta-thalassemia alleles)",
            "Prenatal Diagnostic Consideration: CVS or amniocentesis for fetal HBB genotyping when both partners carry pathogenic variants",
            "Pre-conception genetic counseling with hematology/genetics specialist",
        ],
        "condition_limitations": [
            "Compound heterozygosity (e.g., HbSC or HbS/beta-thalassemia) causes variable clinical severity not fully reflected by single-locus percentages.",
        ],
    },
    "cystic_fibrosis": {
        "condition_key": "cystic_fibrosis",
        "condition_name": "Cystic Fibrosis",
        "gene": "CFTR",
        "inheritance_pattern": "Autosomal Recessive",
        "supported_in_mvp": True,
        "description": (
            "Multisystem autosomal recessive disorder affecting epithelial chloride "
            "transport caused by biallelic pathogenic variants in the CFTR gene."
        ),
        "screening_options": [
            "Pre-Conception Carrier Screening: Pan-ethnic ACMG/ACOG-aligned CFTR carrier screening panel or full CFTR sequencing",
            "Partner Cascade Testing: Full CFTR gene sequencing if one partner is an identified carrier",
            "Prenatal Diagnostic Consideration: CVS or amniocentesis for targeted CFTR variant analysis if both partners are carriers",
            "Pre-conception genetic counseling for ancestry-adjusted residual risk interpretation",
        ],
        "condition_limitations": [
            "Targeted variant panels do not detect 100% of rare pathogenic CFTR alleles, leaving residual carrier risk.",
            "Certain CFTR variants (e.g., R117H with 5T/7T polythymidine tract) show variable penetrance.",
        ],
    },
    "huntington_disease": {
        "condition_key": "huntington_disease",
        "condition_name": "Huntington Disease",
        "gene": "HTT",
        "inheritance_pattern": "Autosomal Dominant",
        "supported_in_mvp": True,
        "description": (
            "Autosomal dominant progressive neurodegenerative disorder caused by an expanded "
            "CAG trinucleotide repeat (>=40 repeats) in the HTT gene."
        ),
        "screening_options": [
            "Pre-Conception Neurogenetic Counseling: Mandatory specialist pre-test counseling before predictive or reproductive HTT testing",
            "Pre-Conception Molecular Testing: HTT CAG repeat expansion sizing for at-risk symptomatic or consented predictive testing",
            "Prenatal / Reproductive Options: PGT-M (including non-disclosure protocols) vs. prenatal diagnostic testing (CVS/amniocentesis)",
        ],
        "condition_limitations": [
            "Model assumes fully penetrant expanded alleles (>=40 CAG repeats); intermediate (27-35) and reduced-penetrance (36-39) alleles alter penetrance.",
            "Paternal transmission carries higher risk of CAG repeat expansion instability (genetic anticipation).",
            "Autosomal dominant inheritance has no unaffected recessive carrier state for fully penetrant alleles.",
        ],
    },
    "hemophilia_a": {
        "condition_key": "hemophilia_a",
        "condition_name": "Hemophilia A",
        "gene": "F8",
        "inheritance_pattern": "X-Linked Recessive",
        "supported_in_mvp": True,
        "description": (
            "X-linked recessive coagulation factor VIII deficiency caused by pathogenic variants "
            "in the F8 gene on the X chromosome."
        ),
        "screening_options": [
            "Pre-Conception Carrier Testing: Maternal F8 molecular genetic testing (including intron 22/intron 1 inversion and sequencing)",
            "Coagulation Workup: Factor VIII clotting activity assay (note: normal FVIII activity does NOT exclude female carrier status)",
            "Prenatal Screening vs. Diagnostic Testing: Non-invasive fetal sex determination (cfDNA screening) vs. diagnostic CVS/amniocentesis for F8 variant",
        ],
        "condition_limitations": [
            "Approximately 30% of Hemophilia A cases arise from de novo F8 variants without prior family history.",
            "Maternal germline mosaicism can produce recurrence risk even when maternal blood DNA appears negative.",
            "Skewed X-chromosome inactivation can cause mild-to-moderate bleeding symptoms in female carriers.",
        ],
    },
    "duchenne_md": {
        "condition_key": "duchenne_md",
        "condition_name": "Duchenne Muscular Dystrophy",
        "gene": "DMD",
        "inheritance_pattern": "X-Linked Recessive",
        "supported_in_mvp": True,
        "description": (
            "X-linked recessive dystrophinopathy caused by pathogenic variants (commonly large "
            "exon deletions/duplications) in the DMD gene on the X chromosome."
        ),
        "screening_options": [
            "Pre-Conception Carrier Testing: Maternal DMD deletion/duplication analysis (MLPA) and full-gene sequencing",
            "Biochemical Adjunct: Serum creatine kinase (CK) — normal CK does NOT exclude female carrier status",
            "Prenatal Screening vs. Diagnostic Testing: Non-invasive fetal sex cfDNA screening vs. confirmatory CVS/amniocentesis for familial DMD variant",
        ],
        "condition_limitations": [
            "Roughly one-third of DMD cases result from de novo variants; maternal germline mosaicism carries a ~10-15% recurrence risk in apparently non-carrier mothers of an affected child.",
            "Female carriers require cardiac surveillance due to potential manifesting cardiomyopathy.",
        ],
    },
}

AR_STATUS_NORMALIZATION = {
    "non_carrier": ("AA", "Not affected & not a carrier (AA)"),
    "AA": ("AA", "Not affected & not a carrier (AA)"),
    "carrier": ("Aa", "Confirmed heterozygous carrier (Aa)"),
    "Aa": ("Aa", "Confirmed heterozygous carrier (Aa)"),
    "affected": ("aa", "Affected homozygous recessive (aa)"),
    "aa": ("aa", "Affected homozygous recessive (aa)"),
    "unknown": ("Unknown", "Unknown genetic status"),
}

AD_STATUS_NORMALIZATION = {
    "non_carrier": ("dd", "Unaffected / Non-expanded allele (dd)"),
    "AA": ("dd", "Unaffected / Non-expanded allele (dd)"),
    "affected": ("Dd", "Affected / Heterozygous pathogenic variant (Dd)"),
    "Aa": ("Dd", "Affected / Heterozygous pathogenic variant (Dd)"),
    "aa": ("Dd", "Affected / Heterozygous pathogenic variant (Dd)"),
    "unknown": ("Unknown", "Unknown genetic status"),
    # Autosomal dominant does not have an unaffected recessive carrier state
    "carrier": ("InvalidCarrierAD", "Reported 'carrier' (ambiguous for Autosomal Dominant)"),
}

XLINKED_MOTHER_NORMALIZATION = {
    "non_carrier": ("X^A X^A", "Unaffected Non-Carrier Female (X^A X^A)"),
    "AA": ("X^A X^A", "Unaffected Non-Carrier Female (X^A X^A)"),
    "carrier": ("X^A X^a", "Confirmed Carrier Female (X^A X^a)"),
    "Aa": ("X^A X^a", "Confirmed Carrier Female (X^A X^a)"),
    "affected": ("X^a X^a", "Affected Homozygous Female (X^a X^a)"),
    "aa": ("X^a X^a", "Affected Homozygous Female (X^a X^a)"),
    "unknown": ("Unknown", "Unknown maternal genetic status"),
}

XLINKED_FATHER_NORMALIZATION = {
    "non_carrier": ("X^A Y", "Unaffected Male (X^A Y)"),
    "AA": ("X^A Y", "Unaffected Male (X^A Y)"),
    "affected": ("X^a Y", "Affected Male (X^a Y)"),
    "aa": ("X^a Y", "Affected Male (X^a Y)"),
    "unknown": ("Unknown", "Unknown paternal genetic status"),
    # Hemizygous XY males cannot be asymptomatic X-linked recessive carriers
    "carrier": ("InvalidMaleCarrier", "Reported 'carrier' (biologically invalid for XY male X-linked recessive)"),
    "Aa": ("InvalidMaleCarrier", "Reported 'carrier' (biologically invalid for XY male X-linked recessive)"),
}

DEFAULT_ASSUMPTIONS_AND_LIMITATIONS = [
    "Assumes single-gene Mendelian transmission with accurate biological parentage and validated laboratory testing.",
    "Does not account for de novo mutations, gonadal/germline mosaicism, or modifier genes unless noted per condition.",
    "Residual risk may remain if targeted panels rather than full-gene sequencing/deletion analysis were performed.",
    "Educational prototype only; clinical management must be guided by a qualified physician or certified genetic counselor.",
]


def _normalize_lookup(raw_status: str, table: Dict[str, Tuple[str, str]]) -> Tuple[str, str]:
    key = (raw_status or "unknown").strip()
    if key in table:
        return table[key]
    lowered = key.lower()
    if lowered in table:
        return table[lowered]
    return ("Unknown", "Unknown genetic status")


def _canonical_ar_genotype(a1: str, a2: str) -> str:
    alleles = sorted([a1, a2], key=lambda x: 0 if x == "A" else 1)
    return f"{alleles[0]}{alleles[1]}"


def _canonical_ad_genotype(a1: str, a2: str) -> str:
    alleles = sorted([a1, a2], key=lambda x: 0 if x == "D" else 1)
    return f"{alleles[0]}{alleles[1]}"


def list_supported_conditions() -> List[Dict[str, Any]]:
    """Return all conditions in the catalog with inheritance pattern metadata."""
    return list(CONDITION_CATALOG.values())


def _insufficient_response(
    condition: Dict[str, Any],
    mother_label: str,
    father_label: str,
    mother_genotype: str,
    father_genotype: str,
    missing_info: List[str],
    summary: str,
) -> Dict[str, Any]:
    return {
        "condition_key": condition["condition_key"],
        "condition_name": condition["condition_name"],
        "gene": condition["gene"],
        "inheritance_pattern": condition["inheritance_pattern"],
        "supported_in_mvp": True,
        "calculation_status": "insufficient_information",
        "mother_status_label": mother_label,
        "father_status_label": father_label,
        "mother_genotype": mother_genotype,
        "father_genotype": father_genotype,
        "affected_probability": None,
        "carrier_probability": None,
        "unaffected_non_carrier_probability": None,
        "genotype_breakdown": {},
        "sex_stratified_summary": {},
        "punnett_square": [],
        "maternal_alleles": [],
        "paternal_alleles": [],
        "missing_information": missing_info,
        "per_pregnancy_statement": PER_PREGNANCY_STATEMENT,
        "family_history_note": FAMILY_HISTORY_NOTE,
        "assumptions_and_limitations": DEFAULT_ASSUMPTIONS_AND_LIMITATIONS + condition.get("condition_limitations", []),
        "screening_options": condition["screening_options"],
        "clinical_summary": summary,
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }


def _calculate_autosomal_recessive(
    condition: Dict[str, Any], mother_status: str, father_status: str
) -> Dict[str, Any]:
    mother_genotype, mother_label = _normalize_lookup(mother_status, AR_STATUS_NORMALIZATION)
    father_genotype, father_label = _normalize_lookup(father_status, AR_STATUS_NORMALIZATION)

    missing_info: List[str] = []
    if mother_genotype == "Unknown":
        missing_info.append(
            f"Confirmed maternal {condition['gene']} ({condition['condition_name']}) genetic/carrier test result is missing."
        )
    if father_genotype == "Unknown":
        missing_info.append(
            f"Confirmed paternal {condition['gene']} ({condition['condition_name']}) genetic/carrier test result is missing."
        )
    if missing_info:
        return _insufficient_response(
            condition,
            mother_label,
            father_label,
            mother_genotype,
            father_genotype,
            missing_info,
            (
                f"Insufficient genetic information to calculate {condition['condition_name']} risk. "
                "Both biological parents require confirmed carrier or diagnostic testing; family history alone cannot substitute."
            ),
        )

    maternal_alleles = [mother_genotype[0], mother_genotype[1]]
    paternal_alleles = [father_genotype[0], father_genotype[1]]
    punnett_square: List[List[Dict[str, Any]]] = []
    counts = {"AA": 0, "Aa": 0, "aa": 0}

    for m_allele in maternal_alleles:
        row: List[Dict[str, Any]] = []
        for p_allele in paternal_alleles:
            child_gt = _canonical_ar_genotype(m_allele, p_allele)
            counts[child_gt] += 1
            pheno = (
                "Unaffected (Non-Carrier)"
                if child_gt == "AA"
                else "Unaffected Carrier"
                if child_gt == "Aa"
                else "Affected"
            )
            row.append(
                {
                    "genotype": child_gt,
                    "phenotype": pheno,
                    "probability_percent": 25.0,
                    "maternal_allele": m_allele,
                    "paternal_allele": p_allele,
                }
            )
        punnett_square.append(row)

    aa_pct = round((counts["aa"] / 4.0) * 100, 1)
    carrier_pct = round((counts["Aa"] / 4.0) * 100, 1)
    non_carrier_pct = round((counts["AA"] / 4.0) * 100, 1)

    return {
        "condition_key": condition["condition_key"],
        "condition_name": condition["condition_name"],
        "gene": condition["gene"],
        "inheritance_pattern": condition["inheritance_pattern"],
        "supported_in_mvp": True,
        "calculation_status": "completed",
        "mother_status_label": mother_label,
        "father_status_label": father_label,
        "mother_genotype": mother_genotype,
        "father_genotype": father_genotype,
        "affected_probability": aa_pct,
        "carrier_probability": carrier_pct,
        "unaffected_non_carrier_probability": non_carrier_pct,
        "genotype_breakdown": {"AA": non_carrier_pct, "Aa": carrier_pct, "aa": aa_pct},
        "sex_stratified_summary": {},
        "punnett_square": punnett_square,
        "maternal_alleles": maternal_alleles,
        "paternal_alleles": paternal_alleles,
        "missing_information": [],
        "per_pregnancy_statement": PER_PREGNANCY_STATEMENT,
        "family_history_note": FAMILY_HISTORY_NOTE,
        "assumptions_and_limitations": DEFAULT_ASSUMPTIONS_AND_LIMITATIONS + condition.get("condition_limitations", []),
        "screening_options": condition["screening_options"],
        "clinical_summary": (
            f"For {condition['condition_name']} ({condition['gene']}, Autosomal Recessive) with "
            f"maternal genotype {mother_genotype} and paternal genotype {father_genotype}, each pregnancy "
            f"independently has a {aa_pct:g}% probability of being affected (aa), a {carrier_pct:g}% probability "
            f"of being an unaffected carrier (Aa), and a {non_carrier_pct:g}% probability of being neither affected nor a carrier (AA)."
        ),
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }


def _calculate_autosomal_dominant(
    condition: Dict[str, Any], mother_status: str, father_status: str
) -> Dict[str, Any]:
    mother_genotype, mother_label = _normalize_lookup(mother_status, AD_STATUS_NORMALIZATION)
    father_genotype, father_label = _normalize_lookup(father_status, AD_STATUS_NORMALIZATION)

    missing_info: List[str] = []
    if mother_genotype in ("Unknown", "InvalidCarrierAD"):
        missing_info.append(
            f"Confirmed maternal {condition['gene']} status (Affected Dd vs. Unaffected dd) is required; autosomal dominant disorders do not use an unaffected recessive carrier state."
        )
    if father_genotype in ("Unknown", "InvalidCarrierAD"):
        missing_info.append(
            f"Confirmed paternal {condition['gene']} status (Affected Dd vs. Unaffected dd) is required; autosomal dominant disorders do not use an unaffected recessive carrier state."
        )
    if missing_info:
        return _insufficient_response(
            condition,
            mother_label,
            father_label,
            mother_genotype,
            father_genotype,
            missing_info,
            (
                f"Insufficient or ambiguous genetic status for {condition['condition_name']} (Autosomal Dominant). "
                "Both biological parents require confirmed molecular HTT repeat status (Affected Dd vs. Unaffected dd)."
            ),
        )

    maternal_alleles = [mother_genotype[0], mother_genotype[1]]
    paternal_alleles = [father_genotype[0], father_genotype[1]]
    punnett_square: List[List[Dict[str, Any]]] = []
    counts = {"DD": 0, "Dd": 0, "dd": 0}

    for m_allele in maternal_alleles:
        row: List[Dict[str, Any]] = []
        for p_allele in paternal_alleles:
            child_gt = _canonical_ad_genotype(m_allele, p_allele)
            counts[child_gt] += 1
            pheno = (
                "Affected (Homozygous Variant)"
                if child_gt == "DD"
                else "Affected (Inherits Dominant Allele)"
                if child_gt == "Dd"
                else "Unaffected (Non-Expanded)"
            )
            row.append(
                {
                    "genotype": child_gt,
                    "phenotype": pheno,
                    "probability_percent": 25.0,
                    "maternal_allele": m_allele,
                    "paternal_allele": p_allele,
                }
            )
        punnett_square.append(row)

    affected_pct = round(((counts["DD"] + counts["Dd"]) / 4.0) * 100, 1)
    unaffected_pct = round((counts["dd"] / 4.0) * 100, 1)

    return {
        "condition_key": condition["condition_key"],
        "condition_name": condition["condition_name"],
        "gene": condition["gene"],
        "inheritance_pattern": condition["inheritance_pattern"],
        "supported_in_mvp": True,
        "calculation_status": "completed",
        "mother_status_label": mother_label,
        "father_status_label": father_label,
        "mother_genotype": mother_genotype,
        "father_genotype": father_genotype,
        "affected_probability": affected_pct,
        "carrier_probability": 0.0,
        "unaffected_non_carrier_probability": unaffected_pct,
        "genotype_breakdown": {
            "DD": round((counts["DD"] / 4.0) * 100, 1),
            "Dd": round((counts["Dd"] / 4.0) * 100, 1),
            "dd": unaffected_pct,
        },
        "sex_stratified_summary": {},
        "punnett_square": punnett_square,
        "maternal_alleles": maternal_alleles,
        "paternal_alleles": paternal_alleles,
        "missing_information": [],
        "per_pregnancy_statement": PER_PREGNANCY_STATEMENT,
        "family_history_note": FAMILY_HISTORY_NOTE,
        "assumptions_and_limitations": DEFAULT_ASSUMPTIONS_AND_LIMITATIONS + condition.get("condition_limitations", []),
        "screening_options": condition["screening_options"],
        "clinical_summary": (
            f"For {condition['condition_name']} ({condition['gene']}, Autosomal Dominant) with "
            f"maternal genotype {mother_genotype} and paternal genotype {father_genotype}, each pregnancy "
            f"independently has a {affected_pct:g}% probability of inheriting the dominant pathogenic allele "
            f"and a {unaffected_pct:g}% probability of being unaffected (dd). Autosomal dominant conditions have no unaffected recessive carrier state."
        ),
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }


def _calculate_x_linked_recessive(
    condition: Dict[str, Any], mother_status: str, father_status: str
) -> Dict[str, Any]:
    mother_genotype, mother_label = _normalize_lookup(mother_status, XLINKED_MOTHER_NORMALIZATION)
    father_genotype, father_label = _normalize_lookup(father_status, XLINKED_FATHER_NORMALIZATION)

    missing_info: List[str] = []
    if mother_genotype == "Unknown":
        missing_info.append(
            f"Confirmed maternal {condition['gene']} ({condition['condition_name']}) genetic carrier test is missing."
        )
    if father_genotype in ("Unknown", "InvalidMaleCarrier"):
        missing_info.append(
            f"Confirmed paternal {condition['gene']} status (Unaffected X^A Y vs. Affected X^a Y) is required; biological XY males cannot be asymptomatic recessive carriers."
        )
    if missing_info:
        return _insufficient_response(
            condition,
            mother_label,
            father_label,
            mother_genotype,
            father_genotype,
            missing_info,
            (
                f"Insufficient or biologically invalid parental input for {condition['condition_name']} (X-Linked Recessive). "
                "Confirm maternal XX status and paternal XY clinical/molecular status before calculation."
            ),
        )

    maternal_alleles = mother_genotype.split()  # e.g. ["X^A", "X^a"]
    paternal_alleles = father_genotype.split()  # e.g. ["X^A", "Y"]

    punnett_square: List[List[Dict[str, Any]]] = []
    affected_count = 0
    carrier_female_count = 0
    unaffected_non_carrier_count = 0
    male_total = 0
    male_affected = 0
    female_total = 0
    female_affected = 0
    female_carrier = 0
    gt_counts: Dict[str, int] = {}

    for m_allele in maternal_alleles:
        row: List[Dict[str, Any]] = []
        for p_allele in paternal_alleles:
            if p_allele == "Y":
                male_total += 1
                child_gt = f"{m_allele} Y"
                if m_allele == "X^a":
                    pheno = "Affected Male (XY)"
                    affected_count += 1
                    male_affected += 1
                else:
                    pheno = "Unaffected Male (XY)"
                    unaffected_non_carrier_count += 1
            else:
                female_total += 1
                pair = sorted([m_allele, p_allele], key=lambda x: 0 if x == "X^A" else 1)
                child_gt = f"{pair[0]} {pair[1]}"
                if pair == ["X^a", "X^a"]:
                    pheno = "Affected Female (XX)"
                    affected_count += 1
                    female_affected += 1
                elif pair == ["X^A", "X^a"]:
                    pheno = "Carrier Female (XX)"
                    carrier_female_count += 1
                    female_carrier += 1
                else:
                    pheno = "Unaffected Non-Carrier Female (XX)"
                    unaffected_non_carrier_count += 1

            gt_counts[child_gt] = gt_counts.get(child_gt, 0) + 1
            row.append(
                {
                    "genotype": child_gt,
                    "phenotype": pheno,
                    "probability_percent": 25.0,
                    "maternal_allele": m_allele,
                    "paternal_allele": p_allele,
                }
            )
        punnett_square.append(row)

    affected_pct = round((affected_count / 4.0) * 100, 1)
    carrier_pct = round((carrier_female_count / 4.0) * 100, 1)
    unaffected_pct = round((unaffected_non_carrier_count / 4.0) * 100, 1)

    sex_stratified = {
        "male_affected_percent": round((male_affected / male_total) * 100, 1) if male_total else 0.0,
        "male_unaffected_percent": round(((male_total - male_affected) / male_total) * 100, 1) if male_total else 0.0,
        "female_affected_percent": round((female_affected / female_total) * 100, 1) if female_total else 0.0,
        "female_carrier_percent": round((female_carrier / female_total) * 100, 1) if female_total else 0.0,
        "female_non_carrier_percent": round(
            ((female_total - female_affected - female_carrier) / female_total) * 100, 1
        )
        if female_total
        else 0.0,
    }

    genotype_breakdown = {k: round((v / 4.0) * 100, 1) for k, v in gt_counts.items()}

    return {
        "condition_key": condition["condition_key"],
        "condition_name": condition["condition_name"],
        "gene": condition["gene"],
        "inheritance_pattern": condition["inheritance_pattern"],
        "supported_in_mvp": True,
        "calculation_status": "completed",
        "mother_status_label": mother_label,
        "father_status_label": father_label,
        "mother_genotype": mother_genotype,
        "father_genotype": father_genotype,
        "affected_probability": affected_pct,
        "carrier_probability": carrier_pct,
        "unaffected_non_carrier_probability": unaffected_pct,
        "genotype_breakdown": genotype_breakdown,
        "sex_stratified_summary": sex_stratified,
        "punnett_square": punnett_square,
        "maternal_alleles": maternal_alleles,
        "paternal_alleles": paternal_alleles,
        "missing_information": [],
        "per_pregnancy_statement": PER_PREGNANCY_STATEMENT,
        "family_history_note": FAMILY_HISTORY_NOTE,
        "assumptions_and_limitations": DEFAULT_ASSUMPTIONS_AND_LIMITATIONS + condition.get("condition_limitations", []),
        "screening_options": condition["screening_options"],
        "clinical_summary": (
            f"For {condition['condition_name']} ({condition['gene']}, X-Linked Recessive) with "
            f"maternal genotype {mother_genotype} and paternal genotype {father_genotype}, overall per-pregnancy "
            f"probabilities are {affected_pct:g}% affected, {carrier_pct:g}% carrier female, and "
            f"{unaffected_pct:g}% unaffected non-carrier. Specifically among sons (XY): {sex_stratified['male_affected_percent']:g}% affected; "
            f"among daughters (XX): {sex_stratified['female_carrier_percent']:g}% carrier and {sex_stratified['female_affected_percent']:g}% affected."
        ),
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }


def calculate_genetic_risk(
    condition_key: str,
    mother_status: str,
    father_status: str,
) -> Dict[str, Any]:
    """Dispatch genetic calculation to the validated inheritance-pattern engine."""
    if condition_key not in CONDITION_CATALOG:
        raise ValueError(f"Unknown condition key: {condition_key}")

    condition = CONDITION_CATALOG[condition_key]
    pattern = condition["inheritance_pattern"]

    if pattern == "Autosomal Recessive":
        return _calculate_autosomal_recessive(condition, mother_status, father_status)
    if pattern == "Autosomal Dominant":
        return _calculate_autosomal_dominant(condition, mother_status, father_status)
    if pattern == "X-Linked Recessive":
        return _calculate_x_linked_recessive(condition, mother_status, father_status)

    raise ValueError(f"Unsupported inheritance pattern: {pattern}")
