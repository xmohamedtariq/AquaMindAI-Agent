"""Branch closure and adversarial boundary-value tests across critical modules."""

from __future__ import annotations

import pytest

from src.safety.auth import (
    SlidingWindowRateLimiter,
    enforce_tenant_scope,
    has_permission,
    issue_session_token,
    safe_resolve_path,
    verify_session_token,
)
from src.tools.audit_chain import append_audit_event, verify_audit_chain
from src.tools.csv_shift_intake import diagnose_shift_csv
from src.tools.forecasting import forecast_plant_operations
from src.tools.marine_intake_guard import build_cross_stage_root_cause
from src.tools.sensor_health import screen_sensor_health
from src.tools.soft_sensors import estimate_soft_sensors
from src.tools.work_order import estimate_roi_from_normalization


def test_work_order_normalization_none_and_non_dict_branches() -> None:
    res_none = estimate_roi_from_normalization(None)
    assert res_none["signal"] == "unavailable"
    assert res_none["physical_action_authorized"] is False

    res_bad = estimate_roi_from_normalization({"delta_pct": "not-a-dict"})
    assert res_bad["signal"] == "unavailable"


def test_marine_intake_guard_normal_thresholds_close_branches() -> None:
    res = build_cross_stage_root_cause(
        turbidity_ntu=1.5,
        chlorophyll_ug_l=1.0,
        dissolved_oxygen_mg_l=7.5,  # >= 3.0 (OK branch)
        sdi_15=2.0,                 # < 3.0 (OK branch)
        sdi_5=3.5,                  # < 6.0 (OK branch)
        dmf_service_hours=12.0,     # < 24.0 (OK branch)
        dmf_backwash_count=2,       # 1..3 (OK branch)
        cartridge_dp_bar=0.45,
        normalized_flow_delta_pct=0.0,
    )
    assert res["primary_origin_stage"] == "indeterminate"
    assert all(st["status"] == "OK" for st in res["stages"])


def test_csv_empty_header_only_missing_cols_and_extra_cols() -> None:
    with pytest.raises(ValueError):
        diagnose_shift_csv(b"", filename="empty.csv")
    with pytest.raises(ValueError):
        diagnose_shift_csv(b"timestamp,feed_temp_c\n", filename="header_only.csv")

    # Missing critical columns + extra unexpected column
    raw = (
        "timestamp,turbidity_ntu,unexpected_tag\n"
        "2026-11-01T00:00:00Z,2.0,99\n"
        "2026-11-01T08:00:00Z,2.2,100\n"
    ).encode("utf-8")
    res = diagnose_shift_csv(raw, filename="missing_crit.csv")
    assert res["temporal_scope"] == "multi_row_window"
    assert "feed_pressure_bar" in res["missing_critical_columns"]
    assert res["abstention_status"]["abstain"] is True
    assert "missing_critical_measurements" in res["abstention_status"]["reason_codes"]
    assert res["physical_action_authorized"] is False


def test_csv_temporal_scope_boundaries() -> None:
    # 1 row -> snapshot
    one = b"timestamp,feed_temp_c,permeate_flow_m3_h,feed_pressure_bar\n2026-11-01T00:00:00Z,25,200,55\n"
    assert diagnose_shift_csv(one)["temporal_scope"] == "snapshot"
    # 2 rows -> multi_row_window
    two = (
        b"timestamp,feed_temp_c,permeate_flow_m3_h,feed_pressure_bar\n"
        b"2026-11-01T00:00:00Z,25,200,55\n"
        b"2026-11-01T08:00:00Z,25,199,55\n"
    )
    assert diagnose_shift_csv(two)["temporal_scope"] == "multi_row_window"
    # 5 rows with valid sorted timestamps -> time_series
    five = (
        "timestamp,feed_temp_c,permeate_flow_m3_h,feed_pressure_bar\n"
        + "\n".join(f"2026-11-01T0{i}:00:00Z,25,{200 - i},55" for i in range(5))
    ).encode("utf-8")
    assert diagnose_shift_csv(five)["temporal_scope"] == "time_series"


def test_sensor_limits_exact_boundaries_and_step_jump() -> None:
    limits = {"feed_temp_c": (10.0, 35.0)}
    # Just below, equal to, equal to upper, just above
    recs = [
        {"timestamp": "2026-11-01T00:00:00Z", "feed_temp_c": 9.9},
        {"timestamp": "2026-11-01T01:00:00Z", "feed_temp_c": 10.0},
        {"timestamp": "2026-11-01T02:00:00Z", "feed_temp_c": 35.0},  # jump of 25.0
        {"timestamp": "2026-11-01T03:00:00Z", "feed_temp_c": 35.1},
    ]
    res = screen_sensor_health(recs, limits=limits)
    oor = [i for i in res["issues"] if i["code"] == "out_of_range_value" and i["field"] == "feed_temp_c"]
    assert oor and oor[0]["count"] == 2
    assert any(i["code"] == "sudden_step_jump" for i in res["issues"])


def test_sensor_flatline_and_non_finite_inf_neg_inf() -> None:
    recs = [
        {"timestamp": f"2026-11-01T0{i}:00:00Z", "permeate_flow_m3_h": 150.0, "feed_pressure_bar": "+inf" if i == 0 else ("-inf" if i == 1 else 55.0)}
        for i in range(5)
    ]
    res = screen_sensor_health(recs, flatline_min_count=5)
    codes = {i["code"] for i in res["issues"]}
    assert "sensor_flatline" in codes
    assert "non_finite_value" in codes


def test_audit_chain_corrupted_entries_and_soft_sensors_forecast() -> None:
    chain = append_audit_event([], "ev1", {"v": 1}, timestamp_utc="2026-11-01T00:00:00Z")
    assert verify_audit_chain(chain)["valid"] is True
    assert verify_audit_chain("not-a-list")["valid"] is False  # type: ignore[arg-type]
    assert verify_audit_chain(["not-a-dict"])["valid"] is False  # type: ignore[list-item]

    tampered_prev = [dict(chain[0], prev_hash="f" * 64)]
    assert verify_audit_chain(tampered_prev)["valid"] is False

    # Exercise soft_sensors and forecasting with clean records
    ss = estimate_soft_sensors(record={"permeate_flow_m3_h": 196, "feed_pressure_bar": 55.5, "concentrate_pressure_bar": 53.3, "temperature_c": 26})
    assert "channels" in ss
    fc = forecast_plant_operations(records=[{"permeate_flow_m3_h": 196, "differential_pressure_bar": 2.1}], horizon_days=30, capacity_m3_day=5000.0)
    assert "domains" in fc


def test_auth_rbac_matrix_and_security_controls(tmp_path) -> None:
    tok = issue_session_token(user_id="op1", role="operations_engineer", tenant_id="plant-a", secret="topsecret", ttl_seconds=60, now=1000)
    assert verify_session_token(tok, secret="topsecret", now=1059) is not None
    assert verify_session_token(tok, secret="topsecret", now=1061) is None
    assert verify_session_token(tok + "x", secret="topsecret", now=1010) is None
    assert has_permission("plant_manager", "review") is True
    assert has_permission("readonly_analyst", "diagnose") is False
    assert enforce_tenant_scope({"tenant_id": "plant-a"}, "plant-b") is False
    with pytest.raises(ValueError):
        safe_resolve_path(tmp_path, "../../secret.txt")
    rl = SlidingWindowRateLimiter(max_requests=1, window_seconds=30)
    assert rl.allow("u1", now=10.0) is True
    assert rl.allow("u1", now=20.0) is False
