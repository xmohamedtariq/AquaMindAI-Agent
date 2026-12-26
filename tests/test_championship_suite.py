"""Comprehensive test suite for all 7 championship modules, API endpoints, and lab report wiring."""

from __future__ import annotations

import copy

import pytest
from fastapi.testclient import TestClient

from src.tools.abstention_certificate import issue_abstention_certificate, should_abstain
from src.tools.audit_chain import append_audit_event, build_audit_entry, verify_audit_chain
from src.tools.carbon_esg import GRID_PROFILES, estimate_carbon_esg
from src.tools.forecasting import forecast_plant_operations
from src.tools.marine_intake_guard import assess_marine_intake_risk
from src.tools.soft_sensors import estimate_soft_sensors
from src.tools.what_if import list_what_if_scenarios, run_what_if_scenario
from web_app import app

EXPECTED_FORECAST_DOMAINS = {
    "normalized_permeate_flow",
    "differential_pressure_bar",
    "specific_energy_consumption_kwh_m3",
    "salt_passage_pct",
    "days_to_cip_threshold",
    "membrane_remaining_life_months",
    "chemical_dosing_cost",
    "energy_cost_overrun",
    "downtime_risk_exposure",
    "recovery_ratio_and_brine",
}


def test_forecasting_all_10_domains_and_empty_fallback() -> None:
    res_empty = forecast_plant_operations(records=None, horizon_days=30, capacity_m3_day=5000.0)
    assert res_empty["mode"] == "read_only_advisory"
    assert res_empty["physical_action_authorized"] is False
    assert res_empty["used_synthetic_fallback"] is True
    assert set(res_empty["domains"].keys()) == EXPECTED_FORECAST_DOMAINS

    for fin_key in ("chemical_dosing_cost", "energy_cost_overrun", "downtime_risk_exposure"):
        dom = res_empty["domains"][fin_key]
        assert "usd" in dom and "aed" in dom
        assert dom["aed"] == pytest.approx(round(dom["usd"] * 3.6725, 2), abs=0.05)

    sample_records = [
        {"permeate_flow_m3_h": 200.0, "differential_pressure_bar": 2.0, "specific_energy_consumption": 3.1, "recovery_pct": 45.0},
        {"permeate_flow_m3_h": 195.0, "differential_pressure_bar": 2.1, "specific_energy_consumption": 3.15, "recovery_pct": 44.8},
        {"permeate_flow_m3_h": 190.0, "differential_pressure_bar": 2.25, "specific_energy_consumption": 3.22, "recovery_pct": 44.5},
        {"permeate_flow_m3_h": 185.0, "differential_pressure_bar": 2.35, "specific_energy_consumption": 3.28, "recovery_pct": 44.2},
    ]
    res = forecast_plant_operations(records=sample_records, horizon_days=30, capacity_m3_day=5000.0)
    assert res["used_synthetic_fallback"] is False
    assert res["domains"]["normalized_permeate_flow"]["projected_value"] < 185.0
    assert res["domains"]["differential_pressure_bar"]["projected_value"] > 2.35


@pytest.mark.parametrize("profile", list(GRID_PROFILES.keys()))
def test_carbon_esg_all_3_profiles(profile: str) -> None:
    res = estimate_carbon_esg(grid_profile=profile)
    assert res["mode"] == "read_only_advisory"
    assert res["physical_action_authorized"] is False
    assert res["grid_profile"] == profile
    assert res["total_co2e_avoided_tons"] > 0
    assert res["estimated_carbon_value_aed"] == pytest.approx(
        round(res["estimated_carbon_value_usd"] * 3.6725, 2), abs=0.05
    )
    assert "illustrative" in res["esg_summary"].lower()


def test_what_if_all_5_scenarios() -> None:
    scenarios = list_what_if_scenarios()
    assert len(scenarios) == 5
    for name in scenarios:
        res = run_what_if_scenario(scenario=name, capacity_m3_day=5000.0)
        assert res["scenario"] == name
        assert res["human_approval_required"] is True
        assert res["physical_action_authorized"] is False
        assert res["mode"] == "read_only_advisory"
        assert "annual_cost_delta_usd" in res["deltas"]
        assert "annual_cost_delta_aed" in res["deltas"]


def test_soft_sensors_4_virtual_channels() -> None:
    res = estimate_soft_sensors(
        record={"permeate_flow_m3_h": 195.0, "feed_pressure_bar": 56.0, "concentrate_pressure_bar": 53.7, "temperature_c": 22.0},
        baseline={"permeate_flow_m3_h": 205.0, "differential_pressure_bar": 2.0, "feed_pressure_bar": 55.0},
    )
    assert res["mode"] == "read_only_advisory"
    assert res["physical_action_authorized"] is False
    expected = {
        "virtual_normalized_flow",
        "virtual_differential_pressure_bar",
        "virtual_fouling_index",
        "virtual_sec_kwh_m3",
    }
    assert set(res["channels"].keys()) == expected
    for ch in res["channels"].values():
        assert ch["is_virtual"] is True
        assert ch["requires_physical_verification"] is True
        assert "low" in ch["confidence_band"]
        assert "high" in ch["confidence_band"]
        assert "confidence_pct" in ch["confidence_band"]


def test_audit_chain_verify_and_tamper_detection() -> None:
    chain = append_audit_event([], "report_created", {"report_id": "R-01"})
    chain = append_audit_event(chain, "engineer_review", {"status": "pending"})
    chain = append_audit_event(chain, "export", {"currency": "AED"})

    ok = verify_audit_chain(chain)
    assert ok["valid"] is True
    assert ok["entry_count"] == 3
    assert ok["tampered_index"] is None
    assert ok["physical_action_authorized"] is False

    tampered = copy.deepcopy(chain)
    tampered[1]["payload"]["status"] = "approved_forged"
    bad = verify_audit_chain(tampered)
    assert bad["valid"] is False
    assert bad["tampered_index"] == 1
    assert bad["reason"] is not None


def test_marine_intake_guard_alerts() -> None:
    res = assess_marine_intake_risk(
        turbidity_ntu=18.0,
        chlorophyll_ug_l=14.0,
        oil_sheen_detected=True,
        temp_c=31.0,
        shutdown_hours=30.0,
        dissolved_oxygen_mg_l=2.5,
    )
    assert res["overall_risk"] == "critical"
    assert res["physical_action_authorized"] is False
    codes = {a["code"] for a in res["alerts"]}
    assert "hab_red_tide_algal_bloom" in codes
    assert "oil_sheen_hydrocarbon_spike" in codes
    assert "shutdown_biofouling_stagnation" in codes


def test_abstention_certificate_triggers_and_sha256_link() -> None:
    assert should_abstain(safety_blocked=True)["abstain"] is True
    assert should_abstain(sensor_health={"healthy": False})["abstain"] is True
    assert should_abstain(confidence_score=0.40, min_confidence=0.65)["abstain"] is True
    assert should_abstain(sensor_health={"healthy": True}, safety_blocked=False, confidence_score=0.90)["abstain"] is False

    cert = issue_abstention_certificate(
        reason_code="safety_policy_blocked",
        trigger_summary="Blocked unsafe actuation request.",
        user_request_excerpt="open valve now",
    )
    assert cert["certificate_id"].startswith("ABST-")
    assert cert["decision"] == "abstain_human_review_required"
    assert cert["mode"] == "read_only_advisory"
    assert cert["physical_action_authorized"] is False
    assert verify_audit_chain([cert["audit_entry"]])["valid"] is True


def test_all_7_new_api_endpoints_and_integrated_lab_reports() -> None:
    client = TestClient(app)

    assert client.get("/api/forecast?horizon_days=30&capacity_m3_day=5000").status_code == 200
    assert client.get("/api/carbon-esg?grid_profile=uae_dewa_illustrative&annual_production_m3=1650000").status_code == 200
    assert client.get("/api/what-if?scenario=delay_cip_14d&capacity_m3_day=5000").status_code == 200
    assert client.post(
        "/api/soft-sensors",
        json={"record": {"permeate_flow_m3_h": 190.0, "feed_pressure_bar": 55.0}},
    ).status_code == 200
    assert client.get("/api/marine-intake?turbidity_ntu=2.0&chlorophyll_ug_l=1.5&shutdown_hours=0").status_code == 200

    entry = build_audit_entry("test_event", {"k": "v"})
    r_verify = client.post("/api/audit-chain/verify", json={"chain": [entry]})
    assert r_verify.status_code == 200
    assert r_verify.json()["valid"] is True

    r_abst = client.post(
        "/api/abstention/check",
        json={"sensor_health": {"healthy": True}, "safety_blocked": False, "confidence_score": 0.9},
    )
    assert r_abst.status_code == 200
    assert r_abst.json()["abstain"] is False

    # Integrated Lab Reports wired to real audit_chain, forecasting, carbon_esg, etc.
    r_en = client.get("/api/report/html?lang=en&currency=USD")
    assert r_en.status_code == 200
    assert 'dir="ltr"' in r_en.text
    assert "src.tools.audit_chain.build_audit_entry" in r_en.text
    assert "Normalized Permeate Flow" in r_en.text
    assert "0.40 kg CO₂e/kWh" in r_en.text

    r_ar = client.get("/api/report/html?lang=ar&currency=AED")
    assert r_ar.status_code == 200
    assert 'dir="rtl"' in r_ar.text
    assert "AED" in r_ar.text
    assert "src.tools.audit_chain.build_audit_entry" in r_ar.text
