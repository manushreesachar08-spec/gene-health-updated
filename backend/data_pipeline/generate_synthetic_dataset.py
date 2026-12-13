"""Generate Dataset B (Synthetic ML Cohort) and Dataset C (Synthetic Patient Profiles).

All labels in Dataset B are explicitly simulated from Mendelian genetic rules and
synthetic missingness scenarios; they are NOT clinical patient outcomes.
Grouped splitting by `scenario_group_id` prevents data leakage between train and test.
"""

import json
import random
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SYNTHETIC_DIR = ROOT_DIR / "data" / "synthetic"

CONDITIONS_META = [
    ("beta_thalassemia", "Beta-Thalassemia", "Autosomal Recessive"),
    ("sickle_cell", "Sickle Cell Disease", "Autosomal Recessive"),
    ("cystic_fibrosis", "Cystic Fibrosis", "Autosomal Recessive"),
    ("huntington_disease", "Huntington Disease", "Autosomal Dominant"),
    ("hemophilia_a", "Hemophilia A", "X-Linked Recessive"),
    ("duchenne_md", "Duchenne Muscular Dystrophy", "X-Linked Recessive"),
]


def _simulate_outcome(
    inheritance_pattern: str,
    mother_status: str,
    father_status: str,
) -> Dict[str, Any]:
    """Deterministic simulation of Mendelian inheritance outcomes & risk tier."""
    if mother_status == "unknown" or father_status == "unknown":
        return {
            "simulated_affected_prob": None,
            "simulated_carrier_prob": None,
            "simulated_risk_tier": "Insufficient_Info",
        }

    if inheritance_pattern == "Autosomal Recessive":
        if mother_status == "affected" and father_status == "affected":
            aff, car = 100.0, 0.0
        elif (mother_status == "affected" and father_status == "carrier") or (
            father_status == "affected" and mother_status == "carrier"
        ):
            aff, car = 50.0, 50.0
        elif (mother_status == "affected" and father_status == "non_carrier") or (
            father_status == "affected" and mother_status == "non_carrier"
        ):
            aff, car = 0.0, 100.0
        elif mother_status == "carrier" and father_status == "carrier":
            aff, car = 25.0, 50.0
        elif mother_status == "carrier" or father_status == "carrier":
            aff, car = 0.0, 50.0
        else:
            aff, car = 0.0, 0.0
    elif inheritance_pattern == "Autosomal Dominant":
        # Mapping: affected -> heterozygous Dd (most common clinical scenario), non_carrier -> dd
        if mother_status == "affected" and father_status == "affected":
            aff, car = 75.0, 0.0
        elif mother_status == "affected" or father_status == "affected":
            aff, car = 50.0, 0.0
        else:
            aff, car = 0.0, 0.0
    else:
        # X-Linked Recessive (mother: non_carrier/carrier/affected; father: non_carrier/affected)
        if mother_status == "affected" and father_status == "affected":
            aff, car = 100.0, 0.0
        elif mother_status == "affected" and father_status == "non_carrier":
            aff, car = 50.0, 50.0
        elif mother_status == "carrier" and father_status == "affected":
            aff, car = 50.0, 25.0
        elif mother_status == "carrier" and father_status == "non_carrier":
            aff, car = 25.0, 25.0
        elif mother_status == "non_carrier" and father_status == "affected":
            aff, car = 0.0, 50.0
        else:
            aff, car = 0.0, 0.0

    if aff >= 25.0:
        tier = "High_Risk"
    elif car >= 25.0:
        tier = "Carrier_Risk"
    else:
        tier = "Low_Risk"

    return {
        "simulated_affected_prob": aff,
        "simulated_carrier_prob": car,
        "simulated_risk_tier": tier,
    }


def generate_synthetic_cohort(n_rows: int = 1200, seed: int = 42) -> Dict[str, Any]:
    """Create reproducible Dataset B with grouped scenario IDs to avoid train/test leakage."""
    SYNTHETIC_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    rows: List[Dict[str, Any]] = []
    for idx in range(n_rows):
        cond_key, cond_name, pattern = CONDITIONS_META[idx % len(CONDITIONS_META)]

        if pattern == "Autosomal Recessive":
            m_choices = ["non_carrier", "carrier", "affected", "unknown"]
            f_choices = ["non_carrier", "carrier", "affected", "unknown"]
        elif pattern == "Autosomal Dominant":
            m_choices = ["non_carrier", "affected", "unknown"]
            f_choices = ["non_carrier", "affected", "unknown"]
        else:
            m_choices = ["non_carrier", "carrier", "affected", "unknown"]
            f_choices = ["non_carrier", "affected", "unknown"]

        mother_status = rng.choice(m_choices)
        father_status = rng.choice(f_choices)

        # Synthetic family history does NOT confirm carrier status; add realistic correlation noise
        maternal_fh = 1 if (mother_status in ("carrier", "affected") and rng.random() < 0.72) or rng.random() < 0.15 else 0
        paternal_fh = 1 if (father_status in ("carrier", "affected") and rng.random() < 0.72) or rng.random() < 0.15 else 0

        unknown_flag = 1 if (mother_status == "unknown" or father_status == "unknown") else 0
        missing_info_count = int(mother_status == "unknown") + int(father_status == "unknown")

        sim = _simulate_outcome(pattern, mother_status, father_status)
        # Canonical scenario group ensures identical genetic configurations stay in same split
        scenario_group_id = f"{cond_key}__{mother_status}__{father_status}"

        rows.append(
            {
                "record_id": f"SYN-{idx + 1:04d}",
                "scenario_group_id": scenario_group_id,
                "condition_key": cond_key,
                "disease_name": cond_name,
                "inheritance_pattern": pattern,
                "mother_status": mother_status,
                "father_status": father_status,
                "mother_confirmed_carrier": int(mother_status == "carrier"),
                "father_confirmed_carrier": int(father_status == "carrier"),
                "mother_affected": int(mother_status == "affected"),
                "father_affected": int(father_status == "affected"),
                "unknown_status_flag": unknown_flag,
                "missing_info_count": missing_info_count,
                "maternal_family_history": maternal_fh,
                "paternal_family_history": paternal_fh,
                "simulated_affected_prob": sim["simulated_affected_prob"],
                "simulated_carrier_prob": sim["simulated_carrier_prob"],
                "simulated_risk_tier": sim["simulated_risk_tier"],
                "label_origin": "SIMULATED_MENDELIAN_RULE_SYNTHETIC",
            }
        )

    df = pd.DataFrame(rows)
    # Stratified grouped split: partition scenario groups within each risk tier so every tier appears in both train and test with 0 group overlap
    rng_split = random.Random(seed)
    train_groups = set()
    test_groups = set()
    for tier, tier_df in df.groupby("simulated_risk_tier"):
        tier_groups = sorted(tier_df["scenario_group_id"].unique())
        rng_split.shuffle(tier_groups)
        cut = max(1, int(len(tier_groups) * 0.72))
        if cut >= len(tier_groups) and len(tier_groups) > 1:
            cut = len(tier_groups) - 1
        train_groups.update(tier_groups[:cut])
        test_groups.update(tier_groups[cut:])

    df["split"] = df["scenario_group_id"].apply(lambda g: "train" if g in train_groups else "test")
    train_df = df[df["split"] == "train"].copy()
    test_df = df[df["split"] == "test"].copy()

    cohort_path = SYNTHETIC_DIR / "synthetic_genetic_cohort.csv"
    train_path = SYNTHETIC_DIR / "synthetic_train.csv"
    test_path = SYNTHETIC_DIR / "synthetic_test.csv"

    df.to_csv(cohort_path, index=False)
    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)

    # Dataset C: Extended synthetic patient profiles covering AD & X-linked cases
    dataset_c = [
        {
            "patient_code": "GB-1006",
            "full_name": "Claire Bennett",
            "age": 31,
            "gender": "Female",
            "contact_phone": "+1-555-0244",
            "contact_email": "claire.bennett@example.org",
            "address": "315 Oakmont Terrace, Demo City",
            "partner_name": "Marcus Bennett",
            "partner_age": 33,
            "partner_gender": "Male",
            "partner_medical_history": "No family history of neuromuscular or neurodegenerative disorders.",
            "known_genetic_conditions": "Huntington Disease Family Risk (Confirmed HTT 42 CAG repeat)",
            "carrier_status": "affected",
            "partner_carrier_status": "non_carrier",
            "genetic_test_results": "Patient confirmed heterozygous HTT CAG expansion (42 repeats); Partner 18/19 repeats.",
            "unknown_genetic_status": "None for HTT.",
            "family_history": "Maternal father diagnosed with Huntington Disease at age 46.",
            "primary_condition_interest": "huntington_disease",
            "assessment_status": "Requires Review",
            "family": [
                ("Evelyn Hayes", "Maternal Grandmother", "maternal", 1, "None reported", "no_known_condition", "Healthy."),
                ("Gregory Hayes", "Maternal Grandfather", "maternal", 1, "Huntington Disease", "affected", "Confirmed HTT expansion."),
                ("Patricia Bennett", "Paternal Grandmother", "paternal", 1, "None reported", "no_known_condition", "Unremarkable."),
                ("Robert Bennett", "Paternal Grandfather", "paternal", 1, "None reported", "no_known_condition", "Unremarkable."),
                ("Diane Hayes", "Mother", "maternal", 2, "Huntington Disease", "affected", "Confirmed HTT expansion."),
                ("Alan Hayes", "Father", "paternal", 2, "None reported", "no_known_condition", "Normal repeats."),
                ("Claire Bennett", "Patient", "patient", 3, "Huntington Disease", "affected", "Confirmed HTT 42 repeats."),
                ("Marcus Bennett", "Partner", "partner", 3, "Huntington Disease", "no_known_condition", "Confirmed non-expanded."),
            ],
        },
        {
            "patient_code": "GB-1007",
            "full_name": "Sophia Patel",
            "age": 29,
            "gender": "Female",
            "contact_phone": "+1-555-0288",
            "contact_email": "sophia.patel@example.org",
            "address": "482 Riverbend Way, Demo City",
            "partner_name": "Arjun Patel",
            "partner_age": 31,
            "partner_gender": "Male",
            "partner_medical_history": "Normal coagulation profile; no bleeding disorder history.",
            "known_genetic_conditions": "Hemophilia A Carrier (Confirmed F8 intron 22 inversion)",
            "carrier_status": "carrier",
            "partner_carrier_status": "non_carrier",
            "genetic_test_results": "Patient confirmed X-linked F8 carrier; Partner unaffected male (X^A Y).",
            "unknown_genetic_status": "None for F8.",
            "family_history": "Maternal brother affected with severe Hemophilia A.",
            "primary_condition_interest": "hemophilia_a",
            "assessment_status": "Requires Review",
            "family": [
                ("Neha Desai", "Maternal Grandmother", "maternal", 1, "Hemophilia A", "confirmed_carrier", "Obligate carrier."),
                ("Kiran Desai", "Maternal Grandfather", "maternal", 1, "None reported", "no_known_condition", "Unaffected."),
                ("Meena Patel", "Paternal Grandmother", "paternal", 1, "None reported", "no_known_condition", "Unaffected."),
                ("Rajesh Patel", "Paternal Grandfather", "paternal", 1, "None reported", "no_known_condition", "Unaffected."),
                ("Kavita Desai", "Mother", "maternal", 2, "Hemophilia A", "confirmed_carrier", "Confirmed F8 carrier."),
                ("Vikram Desai", "Father", "paternal", 2, "None reported", "no_known_condition", "Unaffected."),
                ("Sophia Patel", "Patient", "patient", 3, "Hemophilia A", "confirmed_carrier", "Confirmed F8 carrier."),
                ("Arjun Patel", "Partner", "partner", 3, "Hemophilia A", "no_known_condition", "Unaffected male."),
            ],
        },
    ]

    profiles_path = SYNTHETIC_DIR / "synthetic_patient_profiles.json"
    profiles_path.write_text(json.dumps(dataset_c, indent=2), encoding="utf-8")

    return {
        "cohort_rows": len(df),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "train_groups": len(train_groups),
        "test_groups": len(test_groups),
        "group_overlap": len(train_groups.intersection(test_groups)),
        "dataset_c_profiles": len(dataset_c),
    }


if __name__ == "__main__":
    print(json.dumps(generate_synthetic_cohort(), indent=2))
