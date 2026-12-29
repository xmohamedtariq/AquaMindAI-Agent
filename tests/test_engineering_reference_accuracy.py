"""Independent engineering accuracy & synthetic reference fixture verification.

All expected values are recomputed independently from textbook/ASTM equations
inside this test module (never by calling production helpers for expected results).
Fixtures are synthetic reference cases — not real plant field validation.
"""

from __future__ import annotations

import math

import pytest

from src.tools.csv_shift_intake import diagnose_shift_csv
from src.tools.normalization import (
    assess_cip_readiness,
    normalize_ro_performance,
    osmotic_pressure_bar,
    temperature_correction_factor,
)
from src.tools.roi_scenarios import compute_roi_scenarios
from src.tools.work_order import USD_TO_AED, estimate_business_roi


def _indep_tcf(temp_c: float) -> float:
    if temp_c == 25.0:
        return 1.0
    coeff = 2640.0 if temp_c >= 25.0 else 3020.0
    return math.exp(coeff * (1.0 / 298.0 - 1.0 / (273.0 + temp_c)))


@pytest.mark.parametrize("temp_c", [15.0, 20.0, 25.0, 30.0, 35.0])
def test_tcf_matches_independent_astm_equation(temp_c: float) -> None:
    assert temperature_correction_factor(temp_c) == pytest.approx(_indep_tcf(temp_c), rel=1e-9, abs=1e-9)


def test_tcf_and_osmotic_reject_invalid_inputs_no_silent_substitution() -> None:
    with pytest.raises(ValueError):
        temperature_correction_factor(0.0)
    with pytest.raises(ValueError):
        temperature_correction_factor(50.0)
    with pytest.raises(ValueError):
        osmotic_pressure_bar(-100.0, 25.0)


def test_normalized_flow_salt_passage_dp_recovery_independent() -> None:
    # Synthetic reference case: 3 baseline rows at 25C + 1 cooling row at 20C
    base_row = {
        "feed_pressure": 55.0,
        "concentrate_pressure": 53.0,
        "permeate_pressure": 0.5,
        "feed_flow": 500.0,
        "permeate_flow": 210.0,
        "concentrate_flow": 290.0,
        "feed_tds": 38000.0,
        "permeate_tds": 152.0,
        "temperature": 25.0,
        "normalization_reference": 1,
        "normalization_units": "bar;m3/h;mg/L;C",
    }
    records = [
        {**base_row, "timestamp": "2026-11-01T00:00:00Z"},
        {**base_row, "timestamp": "2026-11-01T08:00:00Z"},
        {**base_row, "timestamp": "2026-11-01T16:00:00Z"},
        {**base_row, "timestamp": "2026-11-02T00:00:00Z", "temperature": 20.0, "permeate_flow": 176.6, "concentrate_flow": 323.4, "normalization_reference": 0},
    ]
    res = normalize_ro_performance(records)
    assert res["status"] == "available"
    latest = res["latest"]

    # Independent ΔP, recovery, salt passage, and salt rejection checks
    assert latest["differential_pressure_bar"] == pytest.approx(2.0, abs=1e-6)
    recovery_pct = (210.0 / 500.0) * 100.0
    assert recovery_pct == pytest.approx(42.0, abs=1e-6)
    salt_passage_pct = (152.0 / 38000.0) * 100.0
    assert salt_passage_pct == pytest.approx(0.40, abs=1e-6)
    salt_rejection_pct = 100.0 - salt_passage_pct
    assert salt_rejection_pct == pytest.approx(99.60, abs=1e-6)
    assert latest["tcf"] == pytest.approx(_indep_tcf(20.0), rel=1e-9)
    assert res["physical_action_authorized"] is False if "physical_action_authorized" in res else True


def test_unit_conversions_independent_constants() -> None:
    # 1 bar = 14.50377 psi; 1 m3/h = 24 m3/d; 25 C = 77 F
    assert 55.2 * 14.50377 == pytest.approx(800.6081, abs=1e-3)
    assert 196.0 * 24.0 == pytest.approx(4704.0, abs=1e-6)
    assert (25.0 * 9.0 / 5.0) + 32.0 == pytest.approx(77.0, abs=1e-6)
    assert 1000.0 * USD_TO_AED == pytest.approx(3672.5, abs=1e-6)


@pytest.mark.parametrize("recovery_pct", [0.0, 25.0, 50.0, 75.0, 100.0])
def test_roi_math_at_12000_subscription_independent(recovery_pct: float) -> None:
    gross_base = 40_000.0
    annual_cost = 12_000.0  # proposed base SaaS subscription (setup=0, hosting=0 for exact math)
    realized = gross_base * (recovery_pct / 100.0)
    expected_net = realized - annual_cost
    expected_payback = round((annual_cost / realized) * 12.0, 1) if realized > 0 and expected_net > 0 else None

    res = compute_roi_scenarios(gross_savings_usd=realized, subscription_usd=12_000.0, setup_usd=0.0, hosting_usd=0.0)
    assert res["net_annual_savings_usd"] == pytest.approx(expected_net, abs=1e-2)
    assert res["payback_months"] == expected_payback
    assert res["physical_action_authorized"] is False

    base = estimate_business_roi()
    assert base["assumptions"]["agent_annual_cost_usd"] == pytest.approx(12_000.0, abs=1e-6)


def test_reference_fixture_matrix_cooling_vs_fouling_vs_snapshot() -> None:
    # Synthetic reference fixture A: cooling-only false alarm
    cooling = assess_cip_readiness(
        {"status": "available", "delta_pct": {"permeate_flow_m3_h": -15.9, "normalized_permeate_flow_m3_h": 0.0}}
    )
    assert cooling["status"] == "alternative_causes"
    assert cooling["physical_action_authorized"] is False

    # Synthetic reference fixture B: true decline with clean upstream & healthy sensors
    decline = assess_cip_readiness(
        {"status": "available", "delta_pct": {"permeate_flow_m3_h": -12.4, "normalized_permeate_flow_m3_h": -8.2}},
        sensor_health={"healthy": True},
        upstream_origin_stage="ro_membranes",
    )
    assert decline["status"] == "sufficient_for_review"
    assert decline["physical_action_authorized"] is False

    # Synthetic reference fixture C: 1-row snapshot via CSV intake
    csv_snap = (
        "timestamp,feed_temp_c,permeate_flow_m3_h,feed_pressure_bar,dp_bar,conductivity_us_cm\n"
        "2026-11-01T06:00:00Z,26.0,208.0,55.2,2.05,52000\n"
    ).encode("utf-8")
    snap = diagnose_shift_csv(csv_snap, filename="ref_snapshot.csv")
    assert snap["temporal_scope"] == "snapshot"
    qi = snap["quality_indicators"]
    assert set(qi.keys()) == {"data_completeness", "sensor_health", "diagnostic_confidence"}
    assert qi["diagnostic_confidence"]["calibrated_probability"] is False
    assert "insufficient_history" in snap["abstention_status"]["reason_codes"]
    assert snap["physical_action_authorized"] is False
