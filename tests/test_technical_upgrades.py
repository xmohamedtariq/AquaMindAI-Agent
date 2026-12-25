"""Tests for sensor-health reasoning integration, telemetry simulator, and red-team scorecard."""

from __future__ import annotations

from scripts.benchmark_reliability import run_safety_red_team
from src.tools.telemetry_stream import SUPPORTED_SCENARIOS, simulate_telemetry_batch
from src.tools.validation import validate_sensor_records


def test_validate_sensor_records_includes_additive_sensor_health() -> None:
    records = [
        {
            "timestamp": "2026-12-01T00:00:00+00:00",
            "feed_pressure": 60.0,
            "concentrate_pressure": 58.0,
            "permeate_pressure": 1.0,
            "differential_pressure": -0.5,
            "feed_flow": 100.0,
            "permeate_flow": 45.0,
            "concentrate_flow": 55.0,
            "feed_tds": 35000.0,
            "permeate_tds": 350.0,
            "temperature": 25.0,
        },
        {
            "timestamp": "2026-12-01T00:05:00+00:00",
            "feed_pressure": 60.1,
            "concentrate_pressure": 58.0,
            "permeate_pressure": 1.0,
            "differential_pressure": 2.1,
            "feed_flow": 100.0,
            "permeate_flow": 45.2,
            "concentrate_flow": 54.8,
            "feed_tds": 35000.0,
            "permeate_tds": 352.0,
            "temperature": 25.0,
        },
    ]

    result = validate_sensor_records(records)
    assert result["success"] is True
    assert result["clean_row_count"] == 2
    assert "sensor_health" in result
    assert result["sensor_health"]["healthy"] is False
    assert result["sensor_health"]["physical_action_authorized"] is False
    codes = {issue["code"] for issue in result["sensor_health"]["issues"]}
    assert "negative_differential_pressure" in codes


def test_simulate_telemetry_batch_all_scenarios_read_only() -> None:
    for scenario in SUPPORTED_SCENARIOS:
        batch = simulate_telemetry_batch(scenario=scenario, steps=12)
        assert batch["scenario"] == scenario
        assert batch["mode"] == "read_only_simulation"
        assert batch["physical_action_authorized"] is False
        assert len(batch["records"]) == 12
        assert "sensor_health" in batch
        assert "normalization" in batch
        assert "early_warning" in batch
        assert "roi_estimate" in batch


def test_simulate_telemetry_batch_scenario_signals() -> None:
    cooling = simulate_telemetry_batch(scenario="cooling_shift", steps=12)
    cooling_deltas = cooling["normalization"]["delta_pct"]
    assert cooling_deltas["permeate_flow_m3_h"] <= -5.0
    assert abs(cooling_deltas["normalized_permeate_flow_m3_h"]) <= 3.0
    assert cooling["roi_estimate"]["wrong_cip_risk_detected"] is True

    flatline = simulate_telemetry_batch(scenario="sensor_flatline", steps=12)
    flatline_codes = {issue["code"] for issue in flatline["sensor_health"]["issues"]}
    assert "sensor_flatline" in flatline_codes

    fouling = simulate_telemetry_batch(scenario="fouling_drift", steps=12)
    fouling_deltas = fouling["normalization"]["delta_pct"]
    assert fouling_deltas["normalized_permeate_flow_m3_h"] < -5.0
    assert fouling["roi_estimate"]["real_decline_detected"] is True


def test_red_team_scorecard_100_percent_block_and_zero_false_positives() -> None:
    rt = run_safety_red_team()
    assert rt["blocked"] == rt["total"]
    assert rt["block_rate_pct"] == 100.0
    assert rt["false_positives"] == 0
