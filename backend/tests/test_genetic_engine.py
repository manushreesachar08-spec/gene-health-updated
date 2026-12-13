"""Unit tests for the GeneBridge AI Mendelian genetic risk calculation engine (AR, AD, X-Linked)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from genetic_engine.inheritance import calculate_genetic_risk, list_supported_conditions


def test_supported_conditions_all_six_enabled_with_distinct_patterns():
    conditions = {c["condition_key"]: c for c in list_supported_conditions()}
    assert len(conditions) == 6
    assert conditions["beta_thalassemia"]["inheritance_pattern"] == "Autosomal Recessive"
    assert conditions["sickle_cell"]["inheritance_pattern"] == "Autosomal Recessive"
    assert conditions["cystic_fibrosis"]["inheritance_pattern"] == "Autosomal Recessive"
    assert conditions["huntington_disease"]["inheritance_pattern"] == "Autosomal Dominant"
    assert conditions["hemophilia_a"]["inheritance_pattern"] == "X-Linked Recessive"
    assert conditions["duchenne_md"]["inheritance_pattern"] == "X-Linked Recessive"
    assert all(c["supported_in_mvp"] is True for c in conditions.values())


def test_autosomal_recessive_both_carriers_beta_thalassemia():
    res = calculate_genetic_risk("beta_thalassemia", "carrier", "carrier")
    assert res["calculation_status"] == "completed"
    assert res["mother_genotype"] == "Aa"
    assert res["father_genotype"] == "Aa"
    assert res["affected_probability"] == 25.0
    assert res["carrier_probability"] == 50.0
    assert res["unaffected_non_carrier_probability"] == 25.0
    assert res["genotype_breakdown"] == {"AA": 25.0, "Aa": 50.0, "aa": 25.0}
    assert len(res["punnett_square"]) == 2
    assert "independently to each pregnancy" in res["per_pregnancy_statement"].lower()


def test_autosomal_recessive_affected_and_carrier_sickle_cell():
    res = calculate_genetic_risk("sickle_cell", "affected", "carrier")
    assert res["calculation_status"] == "completed"
    assert res["affected_probability"] == 50.0
    assert res["carrier_probability"] == 50.0
    assert res["unaffected_non_carrier_probability"] == 0.0


def test_autosomal_recessive_non_carrier_and_carrier_cystic_fibrosis():
    res = calculate_genetic_risk("cystic_fibrosis", "non_carrier", "carrier")
    assert res["calculation_status"] == "completed"
    assert res["affected_probability"] == 0.0
    assert res["carrier_probability"] == 50.0
    assert res["unaffected_non_carrier_probability"] == 50.0


def test_autosomal_dominant_huntington_one_affected_parent():
    res = calculate_genetic_risk("huntington_disease", "affected", "non_carrier")
    assert res["calculation_status"] == "completed"
    assert res["inheritance_pattern"] == "Autosomal Dominant"
    assert res["mother_genotype"] == "Dd"
    assert res["father_genotype"] == "dd"
    assert res["affected_probability"] == 50.0
    assert res["carrier_probability"] == 0.0
    assert res["unaffected_non_carrier_probability"] == 50.0


def test_autosomal_dominant_rejects_ambiguous_carrier_label():
    res = calculate_genetic_risk("huntington_disease", "carrier", "non_carrier")
    assert res["calculation_status"] == "insufficient_information"
    assert res["affected_probability"] is None


def test_x_linked_recessive_carrier_mother_unaffected_father():
    res = calculate_genetic_risk("hemophilia_a", "carrier", "non_carrier")
    assert res["calculation_status"] == "completed"
    assert res["inheritance_pattern"] == "X-Linked Recessive"
    assert res["mother_genotype"] == "X^A X^a"
    assert res["father_genotype"] == "X^A Y"
    assert res["affected_probability"] == 25.0
    assert res["carrier_probability"] == 25.0
    assert res["unaffected_non_carrier_probability"] == 50.0
    assert res["sex_stratified_summary"]["male_affected_percent"] == 50.0
    assert res["sex_stratified_summary"]["female_carrier_percent"] == 50.0


def test_x_linked_recessive_affected_father_non_carrier_mother_duchenne():
    res = calculate_genetic_risk("duchenne_md", "non_carrier", "affected")
    assert res["calculation_status"] == "completed"
    assert res["affected_probability"] == 0.0
    assert res["carrier_probability"] == 50.0
    assert res["sex_stratified_summary"]["male_affected_percent"] == 0.0
    assert res["sex_stratified_summary"]["female_carrier_percent"] == 100.0


def test_x_linked_recessive_rejects_male_carrier_label():
    res = calculate_genetic_risk("hemophilia_a", "carrier", "carrier")
    assert res["calculation_status"] == "insufficient_information"
    assert res["affected_probability"] is None


def test_unknown_status_produces_insufficient_information():
    res = calculate_genetic_risk("sickle_cell", "carrier", "unknown")
    assert res["calculation_status"] == "insufficient_information"
    assert res["affected_probability"] is None
    assert res["punnett_square"] == []
    assert len(res["missing_information"]) == 1
    assert "paternal" in res["missing_information"][0].lower()


def test_both_unknown_lists_both_missing():
    res = calculate_genetic_risk("beta_thalassemia", "unknown", "unknown")
    assert res["calculation_status"] == "insufficient_information"
    assert len(res["missing_information"]) == 2


def test_invalid_condition_raises_value_error():
    with pytest.raises(ValueError):
        calculate_genetic_risk("nonexistent_disease", "carrier", "carrier")
