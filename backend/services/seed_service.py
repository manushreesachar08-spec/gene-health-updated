"""Seed synthetic demonstration data when the SQLite database is empty."""

import json
from sqlalchemy.orm import Session

from genetic_engine.inheritance import calculate_genetic_risk
from models.assessment import Assessment
from models.clinical_note import ClinicalNote
from models.consent import DoctorPatientConsent
from models.doctor import Doctor
from models.family_member import FamilyMember
from models.patient import Patient
from models.patient_account import PatientAccount
from models.patient_report import PatientReportUpload
from security.encryption import encrypt_field
from services.auth_service import hash_password


DEMO_DOCTOR_EMAIL = "dr.sharma@genebridge.demo"
DEMO_DOCTOR_PASSWORD = "GeneBridge2026!"
DEMO_PATIENT_EMAIL = "priya.nair@patient.demo"
DEMO_PATIENT_PASSWORD = "PatientDemo2026!"


def seed_initial_data(db: Session) -> None:
    """Populate initial demo doctor, synthetic patients, family trees, and assessments."""
    existing_doctor = db.query(Doctor).first()
    if not existing_doctor:
        demo_doctor = Doctor(
            full_name="Dr. Ananya Sharma, MD",
            email=DEMO_DOCTOR_EMAIL,
            hashed_password=hash_password(DEMO_DOCTOR_PASSWORD),
            specialty="Clinical Genetics & Pre-Conception Care",
            medical_license_id="DEMO-CG-2026-041",
            clinic_name="GeneBridge Academic Genetics Center",
            phone="+1-555-0101",
            is_demo=True,
        )
        db.add(demo_doctor)
        db.commit()
        db.refresh(demo_doctor)
    else:
        demo_doctor = existing_doctor

    if db.query(Patient).count() > 0:
        # Also ensure Phase 1 Dataset C (GB-1006, GB-1007) and Phase 7-8 Portal/Consent seeds exist
        _seed_dataset_c_if_missing(db, demo_doctor.id)
        _seed_portal_and_consents(db, demo_doctor.id)
        return

    synthetic_patients = [
        {
            "patient_code": "GB-1001",
            "full_name": "Priya Nair",
            "age": 29,
            "gender": "Female",
            "contact_phone": "+1-555-0142",
            "contact_email": "priya.nair@example.org",
            "address": "104 Cedar View Lane, Demo City",
            "partner_name": "Rohan Nair",
            "partner_age": 31,
            "partner_gender": "Male",
            "partner_medical_history": "Mild microcytic anemia noted on routine CBC; confirmed HBB carrier.",
            "known_genetic_conditions": "Beta-Thalassemia Trait (Confirmed Carrier)",
            "carrier_status": "carrier",
            "partner_carrier_status": "carrier",
            "genetic_test_results": "Both partners tested via HPLC & HBB sequencing: heterozygous beta-thalassemia carriers (Aa).",
            "unknown_genetic_status": "None for HBB; extended CFTR panel not yet performed.",
            "family_history": "Maternal uncle diagnosed with Beta-Thalassemia Major; paternal grandfather had mild microcytosis.",
            "primary_condition_interest": "beta_thalassemia",
            "assessment_status": "Completed",
            "family": [
                ("Lakshmi Menon", "Maternal Grandmother", "maternal", 1, "None reported", "no_known_condition", "No clinical anemia reported."),
                ("Raghavan Menon", "Maternal Grandfather", "maternal", 1, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier in prior cascade screen."),
                ("Sarita Iyer", "Paternal Grandmother", "paternal", 1, "None reported", "unknown", "Not tested."),
                ("Devendra Nair", "Paternal Grandfather", "paternal", 1, "Beta-Thalassemia", "unknown", "Historical microcytosis; molecular test unavailable."),
                ("Meera Menon", "Mother", "maternal", 2, "Beta-Thalassemia", "confirmed_carrier", "Confirmed HBB carrier."),
                ("Suresh Nair", "Father", "paternal", 2, "Beta-Thalassemia", "no_known_condition", "Normal HPLC & HBB screen."),
                ("Priya Nair", "Patient", "patient", 3, "Beta-Thalassemia", "confirmed_carrier", "Confirmed HBB carrier (Aa)."),
                ("Rohan Nair", "Partner", "partner", 3, "Beta-Thalassemia", "confirmed_carrier", "Confirmed HBB carrier (Aa)."),
            ],
            "calc": ("beta_thalassemia", "carrier", "carrier"),
        },
        {
            "patient_code": "GB-1002",
            "full_name": "Maya Okafor",
            "age": 27,
            "gender": "Female",
            "contact_phone": "+1-555-0168",
            "contact_email": "maya.okafor@example.org",
            "address": "220 Maplecrest Ave, Demo City",
            "partner_name": "Daniel Brooks",
            "partner_age": 30,
            "partner_gender": "Male",
            "partner_medical_history": "No prior hemoglobinopathy testing documented.",
            "known_genetic_conditions": "Sickle Cell Trait (HbAS Confirmed Carrier)",
            "carrier_status": "carrier",
            "partner_carrier_status": "unknown",
            "genetic_test_results": "Patient confirmed HbAS carrier by HPLC. Partner hemoglobin electrophoresis pending.",
            "unknown_genetic_status": "Partner Sickle Cell (HBB) carrier status is Unknown.",
            "family_history": "Maternal aunt has Sickle Cell Disease; partner family history incomplete.",
            "primary_condition_interest": "sickle_cell",
            "assessment_status": "Requires Review",
            "family": [
                ("Ngozi Eze", "Maternal Grandmother", "maternal", 1, "Sickle Cell Disease", "confirmed_carrier", "Confirmed HbAS."),
                ("Chidi Eze", "Maternal Grandfather", "maternal", 1, "Sickle Cell Disease", "confirmed_carrier", "Confirmed HbAS."),
                ("Evelyn Brooks", "Paternal Grandmother", "paternal", 1, "None reported", "unknown", "Partner lineage not tested."),
                ("Arthur Brooks", "Paternal Grandfather", "paternal", 1, "None reported", "unknown", "Partner lineage not tested."),
                ("Amara Eze", "Mother", "maternal", 2, "Sickle Cell Disease", "affected", "Clinically affected (HbSS)."),
                ("Victor Okafor", "Father", "paternal", 2, "None reported", "no_known_condition", "HbAA confirmed."),
                ("Maya Okafor", "Patient", "patient", 3, "Sickle Cell Disease", "confirmed_carrier", "Confirmed HbAS carrier (Aa)."),
                ("Daniel Brooks", "Partner", "partner", 3, "Sickle Cell Disease", "unknown", "Awaiting HPLC / HBB genotyping."),
            ],
            "calc": ("sickle_cell", "carrier", "unknown"),
        },
        {
            "patient_code": "GB-1003",
            "full_name": "Elena Alvarez",
            "age": 33,
            "gender": "Female",
            "contact_phone": "+1-555-0183",
            "contact_email": "elena.alvarez@example.org",
            "address": "78 Harbor Oak Dr, Demo City",
            "partner_name": "Lucas Miller",
            "partner_age": 34,
            "partner_gender": "Male",
            "partner_medical_history": "Confirmed CFTR F508del carrier on pre-conception panel.",
            "known_genetic_conditions": "No pathogenic CFTR variants detected (AA)",
            "carrier_status": "non_carrier",
            "partner_carrier_status": "carrier",
            "genetic_test_results": "Patient negative on 142-variant CFTR panel; Partner heterozygous CFTR F508del carrier.",
            "unknown_genetic_status": "None for CFTR.",
            "family_history": "Partner cousin has Cystic Fibrosis.",
            "primary_condition_interest": "cystic_fibrosis",
            "assessment_status": "Completed",
            "family": [
                ("Carmen Diaz", "Maternal Grandmother", "maternal", 1, "None reported", "no_known_condition", "No respiratory symptoms."),
                ("Mateo Alvarez", "Maternal Grandfather", "maternal", 1, "None reported", "no_known_condition", "Healthy."),
                ("Clara Miller", "Paternal Grandmother", "paternal", 1, "Cystic Fibrosis", "confirmed_carrier", "Confirmed CFTR carrier."),
                ("Thomas Miller", "Paternal Grandfather", "paternal", 1, "None reported", "unknown", "Not tested."),
                ("Rosa Alvarez", "Mother", "maternal", 2, "None reported", "no_known_condition", "Negative targeted test."),
                ("Carlos Alvarez", "Father", "paternal", 2, "None reported", "no_known_condition", "Negative targeted test."),
                ("Elena Alvarez", "Patient", "patient", 3, "Cystic Fibrosis", "no_known_condition", "Confirmed non-carrier (AA)."),
                ("Lucas Miller", "Partner", "partner", 3, "Cystic Fibrosis", "confirmed_carrier", "Confirmed CFTR carrier (Aa)."),
            ],
            "calc": ("cystic_fibrosis", "non_carrier", "carrier"),
        },
        {
            "patient_code": "GB-1004",
            "full_name": "Hannah Kim",
            "age": 30,
            "gender": "Female",
            "contact_phone": "+1-555-0195",
            "contact_email": "hannah.kim@example.org",
            "address": "512 Birchwood Ct, Demo City",
            "partner_name": "Samuel Park",
            "partner_age": 32,
            "partner_gender": "Male",
            "partner_medical_history": "No known genetic testing performed.",
            "known_genetic_conditions": "Pending carrier screening",
            "carrier_status": "unknown",
            "partner_carrier_status": "unknown",
            "genetic_test_results": "Initial pre-conception intake; carrier screening ordered.",
            "unknown_genetic_status": "Both maternal and paternal genetic carrier statuses are Unknown.",
            "family_history": "Maternal family history unremarkable; paternal uncle had unexplained childhood anemia.",
            "primary_condition_interest": "beta_thalassemia",
            "assessment_status": "Pending Testing",
            "family": [
                ("Soon-Ja Choi", "Maternal Grandmother", "maternal", 1, "None reported", "no_known_condition", "Healthy."),
                ("Min-Ho Choi", "Maternal Grandfather", "maternal", 1, "None reported", "no_known_condition", "Healthy."),
                ("Eun-Hye Park", "Paternal Grandmother", "paternal", 1, "None reported", "unknown", "Records unavailable."),
                ("Joon-Ho Kim", "Paternal Grandfather", "paternal", 1, "Anemia (unspecified)", "unknown", "Not genetically evaluated."),
                ("Ji-Yeon Kim", "Mother", "maternal", 2, "None reported", "unknown", "Awaiting screening."),
                ("Tae-Woo Kim", "Father", "paternal", 2, "None reported", "unknown", "Awaiting screening."),
                ("Hannah Kim", "Patient", "patient", 3, "Beta-Thalassemia", "unknown", "Blood draw scheduled."),
                ("Samuel Park", "Partner", "partner", 3, "Beta-Thalassemia", "unknown", "Blood draw scheduled."),
            ],
            "calc": ("beta_thalassemia", "unknown", "unknown"),
        },
        {
            "patient_code": "GB-1005",
            "full_name": "Nadia Al-Mansoor",
            "age": 28,
            "gender": "Female",
            "contact_phone": "+1-555-0211",
            "contact_email": "nadia.mansoor@example.org",
            "address": "903 Willow Ridge Rd, Demo City",
            "partner_name": "Tariq Al-Mansoor",
            "partner_age": 31,
            "partner_gender": "Male",
            "partner_medical_history": "Beta-Thalassemia Minor (confirmed carrier).",
            "known_genetic_conditions": "Beta-Thalassemia Major (Affected, transfusion-independent mild phenotype)",
            "carrier_status": "affected",
            "partner_carrier_status": "carrier",
            "genetic_test_results": "Patient homozygous HBB variant (aa); Partner heterozygous HBB carrier (Aa).",
            "unknown_genetic_status": "None for HBB.",
            "family_history": "Multiple affected relatives on maternal side; paternal carrier lineage.",
            "primary_condition_interest": "beta_thalassemia",
            "assessment_status": "Requires Review",
            "family": [
                ("Fatima Hassan", "Maternal Grandmother", "maternal", 1, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier."),
                ("Yusuf Hassan", "Maternal Grandfather", "maternal", 1, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier."),
                ("Layla Mansoor", "Paternal Grandmother", "paternal", 1, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier."),
                ("Karim Mansoor", "Paternal Grandfather", "paternal", 1, "None reported", "no_known_condition", "Normal screen."),
                ("Amina Hassan", "Mother", "maternal", 2, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier."),
                ("Zaid Al-Mansoor", "Father", "paternal", 2, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier."),
                ("Nadia Al-Mansoor", "Patient", "patient", 3, "Beta-Thalassemia", "affected", "Confirmed homozygous (aa)."),
                ("Tariq Al-Mansoor", "Partner", "partner", 3, "Beta-Thalassemia", "confirmed_carrier", "Confirmed carrier (Aa)."),
            ],
            "calc": ("beta_thalassemia", "affected", "carrier"),
        },
    ]

    for item in synthetic_patients:
        family_rows = item.pop("family")
        cond_key, mother_st, father_st = item.pop("calc")

        patient = Patient(**item, created_by_doctor_id=demo_doctor.id)
        db.add(patient)
        db.flush()

        for name, rel, lineage, gen, cond, g_status, notes in family_rows:
            db.add(
                FamilyMember(
                    patient_id=patient.id,
                    name=name,
                    relationship_type=rel,
                    lineage=lineage,
                    generation=gen,
                    known_condition=cond,
                    genetic_status=g_status,
                    notes=notes,
                )
            )

        calc_result = calculate_genetic_risk(cond_key, mother_st, father_st)
        assessment_status = (
            "Completed"
            if calc_result["calculation_status"] == "completed"
            else "Requires Review"
        )
        db.add(
            Assessment(
                patient_id=patient.id,
                doctor_id=demo_doctor.id,
                condition_key=calc_result["condition_key"],
                condition_name=calc_result["condition_name"],
                inheritance_pattern=calc_result["inheritance_pattern"],
                mother_status=calc_result["mother_status_label"],
                father_status=calc_result["father_status_label"],
                mother_genotype=calc_result["mother_genotype"],
                father_genotype=calc_result["father_genotype"],
                affected_probability=calc_result["affected_probability"],
                carrier_probability=calc_result["carrier_probability"],
                unaffected_non_carrier_probability=calc_result["unaffected_non_carrier_probability"],
                status=assessment_status,
                missing_information="; ".join(calc_result["missing_information"]),
                result_summary=calc_result["clinical_summary"],
                punnett_json=json.dumps(calc_result["punnett_square"]),
                screening_options_json=json.dumps(calc_result["screening_options"]),
                assumptions_limitations_json=json.dumps(calc_result["assumptions_and_limitations"]),
            )
        )

    db.commit()
    _seed_dataset_c_if_missing(db, demo_doctor.id)
    _seed_portal_and_consents(db, demo_doctor.id)


def _seed_portal_and_consents(db: Session, doctor_id: int) -> None:
    """Seed demo patient account, consent links, encrypted clinical note, and synthetic report."""
    patients = db.query(Patient).all()
    for p in patients:
        existing_consent = (
            db.query(DoctorPatientConsent)
            .filter(
                DoctorPatientConsent.patient_id == p.id,
                DoctorPatientConsent.doctor_id == doctor_id,
            )
            .first()
        )
        if not existing_consent:
            db.add(
                DoctorPatientConsent(
                    patient_id=p.id,
                    doctor_id=doctor_id,
                    status="granted",
                )
            )

    priya = db.query(Patient).filter(Patient.patient_code == "GB-1001").first()
    if priya:
        if not db.query(PatientAccount).filter(PatientAccount.email == DEMO_PATIENT_EMAIL).first():
            db.add(
                PatientAccount(
                    patient_id=priya.id,
                    full_name=priya.full_name,
                    email=DEMO_PATIENT_EMAIL,
                    hashed_password=hash_password(DEMO_PATIENT_PASSWORD),
                    is_demo=True,
                )
            )
        if not db.query(ClinicalNote).filter(ClinicalNote.patient_id == priya.id).first():
            db.add(
                ClinicalNote(
                    patient_id=priya.id,
                    doctor_id=doctor_id,
                    screening_stage="pre_conception_carrier_screening",
                    review_status="Clinician Reviewed",
                    note_text=encrypt_field(
                        "Confirmed both biological partners carry heterozygous HBB variants (Aa x Aa). "
                        "Discussed independent 25% affected / 50% carrier / 25% non-carrier risk per pregnancy "
                        "and pre-conception reproductive counseling options."
                    ),
                )
            )
        if not db.query(PatientReportUpload).filter(PatientReportUpload.patient_id == priya.id).first():
            db.add(
                PatientReportUpload(
                    patient_id=priya.id,
                    title="Synthetic Pre-Conception Hemoglobin HPLC Summary",
                    file_name="synthetic_hplc_gb1001.txt",
                    file_type="txt",
                    summary_text=encrypt_field(
                        "Synthetic Lab Summary: HbA2 elevated (4.8%), consistent with heterozygous beta-thalassemia trait."
                    ),
                )
            )
    db.commit()


def _seed_dataset_c_if_missing(db: Session, doctor_id: int) -> None:
    """Seed Phase 1 Dataset C synthetic profiles (AD & X-linked cases) without overwriting existing rows."""
    from pathlib import Path

    profiles_path = Path(__file__).resolve().parent.parent.parent / "data" / "synthetic" / "synthetic_patient_profiles.json"
    if not profiles_path.exists():
        return

    profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
    for entry in profiles:
        if db.query(Patient).filter(Patient.patient_code == entry["patient_code"]).first():
            continue
        item = dict(entry)
        family_rows = item.pop("family", [])
        patient = Patient(**item, created_by_doctor_id=doctor_id)
        db.add(patient)
        db.flush()

        for name, rel, lineage, gen, cond, g_status, notes in family_rows:
            db.add(
                FamilyMember(
                    patient_id=patient.id,
                    name=name,
                    relationship_type=rel,
                    lineage=lineage,
                    generation=gen,
                    known_condition=cond,
                    genetic_status=g_status,
                    notes=notes,
                )
            )

        calc_result = calculate_genetic_risk(
            patient.primary_condition_interest,
            patient.carrier_status,
            patient.partner_carrier_status,
        )
        db.add(
            Assessment(
                patient_id=patient.id,
                doctor_id=doctor_id,
                condition_key=calc_result["condition_key"],
                condition_name=calc_result["condition_name"],
                inheritance_pattern=calc_result["inheritance_pattern"],
                mother_status=calc_result["mother_status_label"],
                father_status=calc_result["father_status_label"],
                mother_genotype=calc_result["mother_genotype"],
                father_genotype=calc_result["father_genotype"],
                affected_probability=calc_result["affected_probability"],
                carrier_probability=calc_result["carrier_probability"],
                unaffected_non_carrier_probability=calc_result["unaffected_non_carrier_probability"],
                status="Completed" if calc_result["calculation_status"] == "completed" else "Requires Review",
                missing_information="; ".join(calc_result["missing_information"]),
                result_summary=calc_result["clinical_summary"],
                punnett_json=json.dumps(calc_result["punnett_square"]),
                screening_options_json=json.dumps(calc_result["screening_options"]),
                assumptions_limitations_json=json.dumps(calc_result["assumptions_and_limitations"]),
            )
        )
    db.commit()
