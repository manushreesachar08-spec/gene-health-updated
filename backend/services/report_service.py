"""ReportLab PDF generation service for GeneBridge AI assessment reports."""

import io
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from genetic_engine.inheritance import (
    CONDITION_CATALOG,
    DEFAULT_ASSUMPTIONS_AND_LIMITATIONS,
    EDUCATIONAL_DISCLAIMER,
    FAMILY_HISTORY_NOTE,
    PER_PREGNANCY_STATEMENT,
    calculate_genetic_risk,
)
from models.assessment import Assessment
from models.clinical_note import ClinicalNote
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from security.encryption import decrypt_field
from services.assistant_service import CURATED_MEDICAL_REFERENCES


NAVY = colors.HexColor("#0F172A")
TEAL = colors.HexColor("#0D9488")
LIGHT_TEAL = colors.HexColor("#F0FDFA")
LIGHT_BLUE = colors.HexColor("#EFF6FF")
SLATE_BORDER = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_TEXT = colors.HexColor("#92400E")


def normalize_parent_status(raw: Optional[str]) -> str:
    """Normalize stored patient/partner carrier status strings to Mendelian engine inputs."""
    val = (raw or "unknown").strip().lower()
    if val in ("affected", "aa", "dd", "x_affected", "affected_male", "affected_female"):
        return "affected"
    if val in ("carrier", "confirmed_carrier", "aa_carrier", "heterozygous", "carrier_female", "carrier_mother"):
        return "carrier"
    if val in ("non_carrier", "no_known_condition", "unaffected", "normal", "negative"):
        return "non_carrier"
    if val in ("aa_upper",):
        return "AA"
    return "unknown"


def resolve_parental_statuses(patient: Patient) -> Dict[str, str]:
    """Map patient + partner carrier statuses to maternal and paternal roles."""
    p_status = normalize_parent_status(patient.carrier_status)
    partner_status = normalize_parent_status(patient.partner_carrier_status)
    p_gender = (patient.gender or "").strip().lower()
    partner_gender = (patient.partner_gender or "").strip().lower()

    if p_gender == "female" or partner_gender == "male":
        mother_status, father_status = p_status, partner_status
    elif p_gender == "male" or partner_gender == "female":
        mother_status, father_status = partner_status, p_status
    else:
        mother_status, father_status = p_status, partner_status

    condition_key = (patient.primary_condition_interest or "").strip()
    if condition_key not in CONDITION_CATALOG:
        condition_key = "beta_thalassemia"

    return {
        "condition_key": condition_key,
        "mother_status": mother_status,
        "father_status": father_status,
    }


def _safe_json_loads(raw: Optional[str], fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return fallback


def build_clinical_report_data(
    patient: Patient,
    family_members: List[FamilyMember],
    assessment: Optional[Assessment],
    doctor: Optional[Doctor],
    notes: Optional[List[ClinicalNote]] = None,
) -> Dict[str, Any]:
    """Build a complete, structured clinical report dict from stored patient data & Mendelian analysis."""
    contact_phone = decrypt_field(patient.contact_phone) or "Not Available"
    contact_email = decrypt_field(patient.contact_email) or "Not Available"
    address = decrypt_field(patient.address) or "Not Available"
    genetic_test_results = decrypt_field(patient.genetic_test_results) or "Not Available"

    # Run Mendelian engine if no saved assessment exists
    resolved = resolve_parental_statuses(patient)
    if assessment is not None:
        condition_key = assessment.condition_key
        condition_name = assessment.condition_name
        gene = CONDITION_CATALOG.get(condition_key, {}).get("gene", "Unknown")
        inheritance_pattern = assessment.inheritance_pattern
        mother_status = assessment.mother_status
        father_status = assessment.father_status
        mother_genotype = assessment.mother_genotype or "Unknown"
        father_genotype = assessment.father_genotype or "Unknown"
        affected_prob = assessment.affected_probability
        carrier_prob = assessment.carrier_probability
        unaffected_prob = assessment.unaffected_non_carrier_probability
        calc_status = "completed" if affected_prob is not None else "insufficient_information"
        missing_info = [m.strip() for m in (assessment.missing_information or "").split(";") if m.strip()]
        clinical_summary = assessment.result_summary or "Not Available"
        punnett_square = _safe_json_loads(assessment.punnett_json, [])
        screening_options = _safe_json_loads(assessment.screening_options_json, [])
        assumptions = _safe_json_loads(assessment.assumptions_limitations_json, DEFAULT_ASSUMPTIONS_AND_LIMITATIONS)
        sex_stratified = {}
        if calc_status == "completed" and condition_key in CONDITION_CATALOG:
            live = calculate_genetic_risk(
                condition_key=condition_key,
                mother_status=resolved["mother_status"] if mother_status == "Unknown" else (
                    "affected" if "Affected" in mother_status else
                    "carrier" if "Carrier" in mother_status else
                    "non_carrier" if "Non-Carrier" in mother_status or "Unaffected" in mother_status else "unknown"
                ),
                father_status=resolved["father_status"] if father_status == "Unknown" else (
                    "affected" if "Affected" in father_status else
                    "carrier" if "Carrier" in father_status else
                    "non_carrier" if "Non-Carrier" in father_status or "Unaffected" in father_status else "unknown"
                ),
            )
            sex_stratified = live.get("sex_stratified_summary", {})
    else:
        live = calculate_genetic_risk(
            condition_key=resolved["condition_key"],
            mother_status=resolved["mother_status"],
            father_status=resolved["father_status"],
        )
        condition_key = live["condition_key"]
        condition_name = live["condition_name"]
        gene = live["gene"]
        inheritance_pattern = live["inheritance_pattern"]
        mother_status = live["mother_status_label"]
        father_status = live["father_status_label"]
        mother_genotype = live["mother_genotype"]
        father_genotype = live["father_genotype"]
        affected_prob = live["affected_probability"]
        carrier_prob = live["carrier_probability"]
        unaffected_prob = live["unaffected_non_carrier_probability"]
        calc_status = live["calculation_status"]
        missing_info = live["missing_information"]
        clinical_summary = live["clinical_summary"]
        punnett_square = live["punnett_square"]
        screening_options = live["screening_options"]
        assumptions = live["assumptions_and_limitations"]
        sex_stratified = live.get("sex_stratified_summary", {})

    # Risk level classification (strictly from calculated probabilities, never guessed)
    if calc_status != "completed" or affected_prob is None:
        risk_level = "Unknown (Insufficient Data)"
    elif affected_prob >= 25.0:
        risk_level = "Elevated Hereditary Risk"
    elif (carrier_prob or 0.0) > 0.0:
        risk_level = "Carrier Risk Only (Low Affected Risk)"
    else:
        risk_level = "Low Hereditary Risk"

    # Family history serialization
    def _serialize_member(m: FamilyMember) -> Dict[str, Any]:
        return {
            "id": m.id,
            "name": m.name or "Unknown",
            "relationship_type": m.relationship_type or "Unknown",
            "lineage": m.lineage or "unknown",
            "generation": m.generation,
            "known_condition": m.known_condition or "None documented",
            "genetic_status": (m.genetic_status or "unknown").replace("_", " ").title(),
            "notes": m.notes or "",
        }

    all_members = [_serialize_member(m) for m in family_members]
    generations = {
        "generation_1_grandparents": [m for m in all_members if m["generation"] == 1],
        "generation_2_parents": [m for m in all_members if m["generation"] == 2],
        "generation_3_patient_partner": [m for m in all_members if m["generation"] == 3],
    }
    maternal_members = [m for m in all_members if m["lineage"].lower() == "maternal"]
    paternal_members = [m for m in all_members if m["lineage"].lower() == "paternal"]

    clinician_notes = [
        {
            "id": n.id,
            "note_type": n.note_type,
            "content": n.content,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in (notes or [])
    ]

    overall_summary_parts = [
        f"Patient {patient.full_name} ({patient.patient_code}, Age {patient.age}, {patient.gender}) "
        f"was evaluated for {condition_name} ({gene}, {inheritance_pattern}).",
        f"Recorded carrier statuses: Patient = {patient.carrier_status or 'Unknown'}, "
        f"Partner = {patient.partner_carrier_status or 'Unknown'}.",
        clinical_summary,
    ]
    if missing_info:
        overall_summary_parts.append("Missing data requiring clinical follow-up: " + "; ".join(missing_info))

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": EDUCATIONAL_DISCLAIMER,
        "patient_details": {
            "patient_id": patient.id,
            "patient_code": patient.patient_code,
            "full_name": patient.full_name,
            "age": patient.age,
            "gender": patient.gender,
            "contact_phone": contact_phone,
            "contact_email": contact_email,
            "address": address,
            "partner_name": patient.partner_name or "Not Available",
            "partner_age": patient.partner_age if patient.partner_age is not None else "Not Available",
            "partner_gender": patient.partner_gender or "Not Available",
            "assessment_status": patient.assessment_status or "Requires Review",
            "reviewing_clinician": doctor.full_name if doctor else "Assigned Clinician",
        },
        "personal_medical_history": {
            "known_genetic_conditions": patient.known_genetic_conditions or "None documented",
            "genetic_test_results": genetic_test_results,
            "carrier_status": patient.carrier_status or "Unknown",
            "partner_carrier_status": patient.partner_carrier_status or "Unknown",
            "partner_medical_history": patient.partner_medical_history or "Not Available",
            "unknown_genetic_status": patient.unknown_genetic_status or "None recorded",
            "primary_condition_interest": condition_name,
        },
        "three_generation_family_history": {
            "summary": patient.family_history or "Not Available",
            "members": all_members,
            "generations": generations,
            "family_history_note": FAMILY_HISTORY_NOTE,
        },
        "maternal_paternal_history": {
            "maternal_status": mother_status,
            "maternal_genotype": mother_genotype,
            "maternal_members": maternal_members,
            "paternal_status": father_status,
            "paternal_genotype": father_genotype,
            "paternal_members": paternal_members,
        },
        "genetic_findings_and_carrier_status": {
            "condition_key": condition_key,
            "condition_name": condition_name,
            "gene": gene,
            "inheritance_pattern": inheritance_pattern,
            "patient_carrier_status": patient.carrier_status or "Unknown",
            "partner_carrier_status": patient.partner_carrier_status or "Unknown",
            "mother_status": mother_status,
            "mother_genotype": mother_genotype,
            "father_status": father_status,
            "father_genotype": father_genotype,
            "calculation_status": calc_status,
            "missing_information": missing_info,
        },
        "hereditary_risk_assessment": {
            "risk_level": risk_level,
            "summary": clinical_summary,
            "per_pregnancy_statement": PER_PREGNANCY_STATEMENT,
        },
        "inheritance_probabilities": {
            "available": calc_status == "completed" and affected_prob is not None,
            "affected_probability": affected_prob,
            "carrier_probability": carrier_prob,
            "unaffected_non_carrier_probability": unaffected_prob,
            "punnett_square": punnett_square,
            "sex_stratified_summary": sex_stratified,
        },
        "clinical_recommendations": {
            "screening_options": screening_options or [
                "Complete confirmatory carrier screening for both biological partners before risk modeling."
            ],
            "clinician_notes": clinician_notes,
            "assumptions_and_limitations": assumptions,
        },
        "overall_clinical_summary": " ".join(overall_summary_parts),
    }


def generate_assessment_pdf(
    patient: Patient,
    family_members: List[FamilyMember],
    assessment: Optional[Assessment],
    doctor: Optional[Doctor],
    notes: Optional[List[ClinicalNote]] = None,
) -> bytes:
    """Render a comprehensive, structured clinical decision-support PDF using ReportLab."""
    report_data = build_clinical_report_data(
        patient=patient,
        family_members=family_members,
        assessment=assessment,
        doctor=doctor,
        notes=notes,
    )
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"GenHealth Assessment Report - {patient.patient_code}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "GBTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.white,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "GBSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#CCFBF1"),
    )
    section_style = ParagraphStyle(
        "GBSection",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "GBBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
    )
    disclaimer_style = ParagraphStyle(
        "GBDisclaimer",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=WARN_TEXT,
    )

    story = []

    # 1. Header Banner
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    header_table = Table(
        [
            [
                Paragraph("GenHealth — Genetic Risk Assessment Report", title_style),
            ],
            [
                Paragraph(
                    f"AI-Powered Ancestral Genetic Risk Assessment & Clinical Decision Support | Generated: {generated_at}",
                    subtitle_style,
                ),
            ],
        ],
        colWidths=[7.3 * inch],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 8))

    # Mandatory Educational Prototype Disclaimer Banner
    disclaimer_box = Table(
        [
            [
                Paragraph(
                    "<b>NOTICE:</b> Educational decision-support prototype. Not a diagnostic report. "
                    "All genetic risk calculations, screening options, and family history notes must be "
                    "reviewed and interpreted by a qualified clinician or certified genetic counselor.",
                    disclaimer_style,
                )
            ]
        ],
        colWidths=[7.3 * inch],
    )
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#F59E0B")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(disclaimer_box)
    story.append(Spacer(1, 8))

    pd = report_data["patient_details"]
    pmh = report_data["personal_medical_history"]
    fh = report_data["three_generation_family_history"]
    mp = report_data["maternal_paternal_history"]
    gf = report_data["genetic_findings_and_carrier_status"]
    hra = report_data["hereditary_risk_assessment"]
    probs = report_data["inheritance_probabilities"]
    rec = report_data["clinical_recommendations"]

    # 1. Patient & Partner Information
    story.append(Paragraph("1. Patient & Partner Details", section_style))
    info_data = [
        ["Patient ID", pd["patient_code"], "Reviewing Clinician", pd["reviewing_clinician"]],
        ["Patient Name", pd["full_name"], "Partner Name", pd["partner_name"]],
        ["Age / Gender", f"{pd['age']} / {pd['gender']}", "Partner Age / Gender", f"{pd['partner_age']} / {pd['partner_gender']}"],
        ["Contact (Synthetic)", pd["contact_phone"], "Assessment Status", pd["assessment_status"]],
        ["Email (Synthetic)", pd["contact_email"], "Address", str(pd["address"])[:60]],
    ]
    info_table = Table(info_data, colWidths=[1.45 * inch, 2.2 * inch, 1.55 * inch, 2.1 * inch])
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BLUE),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BLUE),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(info_table)

    # 2. Personal Medical History
    story.append(Paragraph("2. Personal Medical History", section_style))
    pmh_rows = [
        ["Known Genetic Conditions", pmh["known_genetic_conditions"]],
        ["Genetic Test Results", pmh["genetic_test_results"]],
        ["Patient Carrier Status", pmh["carrier_status"]],
        ["Partner Carrier Status", pmh["partner_carrier_status"]],
        ["Partner Medical History", pmh["partner_medical_history"]],
        ["Unknown / Pending Status", pmh["unknown_genetic_status"]],
    ]
    pmh_table = Table(pmh_rows, colWidths=[2.1 * inch, 5.2 * inch])
    pmh_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BLUE),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(pmh_table)

    # 3. Three-Generation Family Medical History
    story.append(Paragraph("3. Three-Generation Family Medical History", section_style))
    story.append(Paragraph(f"<i>Summary:</i> {fh['summary']}", body_style))
    story.append(Spacer(1, 4))

    if fh["members"]:
        fam_rows = [["Name", "Relationship", "Lineage", "Gen", "Condition", "Genetic Status"]]
        for m in fh["members"]:
            fam_rows.append(
                [
                    m["name"],
                    m["relationship_type"],
                    m["lineage"].title(),
                    str(m["generation"]),
                    (m["known_condition"] or "None")[:28],
                    m["genetic_status"],
                ]
            )
        fam_table = Table(
            fam_rows,
            colWidths=[1.35 * inch, 1.4 * inch, 0.85 * inch, 0.45 * inch, 1.75 * inch, 1.5 * inch],
        )
        fam_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, SLATE_BORDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(fam_table)
    else:
        story.append(Paragraph("No individual family tree records logged yet (Unknown / Not Available).", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Note:</b> {fh['family_history_note']}", body_style))

    # 4. Maternal & Paternal Genetic History
    story.append(Paragraph("4. Maternal & Paternal Genetic History", section_style))
    mp_rows = [
        ["Maternal Genetic Status", f"{mp['maternal_status']} (Genotype: {mp['maternal_genotype']})"],
        ["Maternal Lineage Relatives", ", ".join(f"{m['name']} ({m['relationship_type']}: {m['genetic_status']})" for m in mp["maternal_members"]) or "Not Available"],
        ["Paternal Genetic Status", f"{mp['paternal_status']} (Genotype: {mp['paternal_genotype']})"],
        ["Paternal Lineage Relatives", ", ".join(f"{m['name']} ({m['relationship_type']}: {m['genetic_status']})" for m in mp["paternal_members"]) or "Not Available"],
    ]
    mp_table = Table(mp_rows, colWidths=[2.1 * inch, 5.2 * inch])
    mp_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_TEAL),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(mp_table)

    # 5. Genetic Findings, Hereditary Risk & Inheritance Probabilities
    story.append(Paragraph("5. Genetic Findings & Hereditary Risk Assessment", section_style))
    assess_rows = [
        ["Condition Assessed", f"{gf['condition_name']} ({gf['gene']}, {gf['inheritance_pattern']})"],
        ["Hereditary Risk Level", hra["risk_level"]],
        ["Calculation Status", "Completed" if probs["available"] else "Insufficient Information (Unknown)"],
        [
            "Affected Probability",
            f"{probs['affected_probability']:g}% per pregnancy" if probs["available"] else "Not Available (Missing parental testing)",
        ],
        [
            "Unaffected Carrier Probability",
            f"{probs['carrier_probability']:g}% per pregnancy" if probs["available"] else "Not Available",
        ],
        [
            "Unaffected Non-Carrier Probability",
            f"{probs['unaffected_non_carrier_probability']:g}% per pregnancy" if probs["available"] else "Not Available",
        ],
    ]
    assess_table = Table(assess_rows, colWidths=[2.4 * inch, 4.9 * inch])
    assess_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_TEAL),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(assess_table)
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Risk Summary:</b> {hra['summary']}", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Per-Pregnancy Rule:</b> {hra['per_pregnancy_statement']}", body_style))

    punnett = probs["punnett_square"]
    if punnett and len(punnett) == 2:
        story.append(Paragraph("6. Punnett Square Outcome Summary", section_style))
        p_rows = [
            [
                "Maternal \\ Paternal",
                f"Paternal Allele: {punnett[0][0].get('paternal_allele', '')}",
                f"Paternal Allele: {punnett[0][1].get('paternal_allele', '')}",
            ]
        ]
        for row in punnett:
            m_allele = row[0].get("maternal_allele", "")
            p_rows.append(
                [
                    f"Maternal Allele: {m_allele}",
                    f"{row[0]['genotype']} — {row[0]['phenotype']} (25%)",
                    f"{row[1]['genotype']} — {row[1]['phenotype']} (25%)",
                ]
            )
        p_table = Table(p_rows, colWidths=[1.8 * inch, 2.75 * inch, 2.75 * inch])
        p_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, 1), (0, -1), LIGHT_BLUE),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(p_table)

    # Missing information
    story.append(Paragraph("7. Missing Genetic Information", section_style))
    missing_text = "; ".join(gf["missing_information"]) if gf["missing_information"] else "No missing parental genetic status recorded for the assessed condition."
    story.append(Paragraph(missing_text, body_style))

    # Clinical Recommendations & Notes
    story.append(Paragraph("8. Clinical Recommendations", section_style))
    for opt in rec["screening_options"]:
        story.append(Paragraph(f"• {opt}", body_style))
    if rec["clinician_notes"]:
        story.append(Spacer(1, 4))
        story.append(Paragraph("<b>Clinician Notes:</b>", body_style))
        for n in rec["clinician_notes"]:
            story.append(Paragraph(f"• [{n['note_type']}] {n['content']}", body_style))

    # Overall Clinical Summary
    story.append(Paragraph("9. Overall Clinical Summary", section_style))
    story.append(Paragraph(report_data["overall_clinical_summary"], body_style))

    story.append(Paragraph("10. Important Assumptions & Limitations", section_style))
    for item in rec["assumptions_and_limitations"]:
        story.append(Paragraph(f"• {item}", body_style))

    # 11. References
    story.append(Paragraph("11. Clinical & Educational References", section_style))
    for ref in CURATED_MEDICAL_REFERENCES:
        story.append(
            Paragraph(
                f"• <b>[{ref['id']}]</b> {ref['title']} — {ref['source']} ({ref['year']})",
                body_style,
            )
        )

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "<b>Final Prototype Notice:</b> Educational decision-support prototype. Not a diagnostic report.",
            disclaimer_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
