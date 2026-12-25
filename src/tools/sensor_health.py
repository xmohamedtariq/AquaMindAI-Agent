"""Sensor health and physical plausibility screening for RO datasets.

Runs BEFORE attributing membrane fouling or scheduling cleaning so faulty,
frozen, or physically impossible instrument readings are surfaced first.
Never authorizes physical plant control.
"""

from __future__ import annotations

import math
from typing import Any

_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "differential_pressure_bar": ("differential_pressure_bar", "differential_pressure", "pressure_drop"),
    "permeate_flow_m3_h": ("permeate_flow_m3_h", "permeate_flow", "product_flow"),
    "feed_flow_m3_h": ("feed_flow_m3_h", "feed_flow"),
    "recovery_pct": ("recovery_pct", "recovery_rate_pct", "recovery", "recovery_percent"),
    "feed_pressure_bar": ("feed_pressure_bar", "feed_pressure"),
    "permeate_tds_mg_l": ("permeate_tds_mg_l", "permeate_tds"),
}

_FLATLINE_FIELDS = (
    "permeate_flow_m3_h",
    "feed_pressure_bar",
    "differential_pressure_bar",
    "permeate_tds_mg_l",
)


def _to_finite_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return num


def _read_field(record: dict[str, Any], canonical: str) -> float | None:
    for key in _FIELD_ALIASES.get(canonical, (canonical,)):
        if key in record and record[key] is not None:
            return _to_finite_float(record[key])
    return None


def screen_sensor_health(
    records: list[dict[str, Any]] | None,
    *,
    flatline_min_count: int = 5,
) -> dict[str, Any]:
    """Screen RO telemetry records for impossible values and frozen sensors."""
    if not records or not isinstance(records, list):
        return {
            "status": "unavailable",
            "healthy": False,
            "issue_count": 0,
            "issues": [],
            "message": "No sensor records available for plausibility screening.",
            "physical_action_authorized": False,
        }

    issues: list[dict[str, Any]] = []
    min_flatline = max(2, int(flatline_min_count))

    neg_dp_indices: list[int] = []
    perm_gt_feed_indices: list[int] = []
    bad_recovery_indices: list[int] = []

    for idx, row in enumerate(records):
        if not isinstance(row, dict):
            continue

        dp = _read_field(row, "differential_pressure_bar")
        if dp is not None and dp < 0.0:
            neg_dp_indices.append(idx)

        perm_flow = _read_field(row, "permeate_flow_m3_h")
        feed_flow = _read_field(row, "feed_flow_m3_h")
        if perm_flow is not None and feed_flow is not None and perm_flow > feed_flow:
            perm_gt_feed_indices.append(idx)

        recovery = _read_field(row, "recovery_pct")
        if recovery is not None and (recovery <= 0.0 or recovery >= 100.0):
            bad_recovery_indices.append(idx)

    if neg_dp_indices:
        issues.append(
            {
                "code": "negative_differential_pressure",
                "severity": "high",
                "field": "differential_pressure_bar",
                "count": len(neg_dp_indices),
                "sample_indices": neg_dp_indices[:5],
                "message": (
                    f"Detected {len(neg_dp_indices)} record(s) with negative differential pressure "
                    "(differential_pressure_bar < 0.0). Verify pressure transmitter calibration before "
                    "attributing fouling."
                ),
            }
        )

    if perm_gt_feed_indices:
        issues.append(
            {
                "code": "permeate_exceeds_feed_flow",
                "severity": "high",
                "field": "permeate_flow_m3_h",
                "count": len(perm_gt_feed_indices),
                "sample_indices": perm_gt_feed_indices[:5],
                "message": (
                    f"Detected {len(perm_gt_feed_indices)} record(s) where permeate flow exceeds "
                    "feed flow (mass balance violation). Check flowmeter calibration and tag mapping."
                ),
            }
        )

    if bad_recovery_indices:
        issues.append(
            {
                "code": "impossible_recovery_pct",
                "severity": "medium",
                "field": "recovery_pct",
                "count": len(bad_recovery_indices),
                "sample_indices": bad_recovery_indices[:5],
                "message": (
                    f"Detected {len(bad_recovery_indices)} record(s) with recovery outside (0%, 100%). "
                    "Verify recovery calculation inputs."
                ),
            }
        )

    for field in _FLATLINE_FIELDS:
        non_null_values = [
            val
            for row in records
            if isinstance(row, dict)
            for val in (_read_field(row, field),)
            if val is not None
        ]
        if len(non_null_values) >= min_flatline:
            tail = non_null_values[-min_flatline:]
            if len(set(tail)) == 1:
                issues.append(
                    {
                        "code": "sensor_flatline",
                        "severity": "medium",
                        "field": field,
                        "count": min_flatline,
                        "constant_value": tail[0],
                        "message": (
                            f"Last {min_flatline} non-null readings for '{field}' are identical "
                            f"({tail[0]}). Possible frozen sensor or stale historian feed."
                        ),
                    }
                )

    has_high = any(issue.get("severity") == "high" for issue in issues)
    status = "issues_detected" if issues else "ok"
    if has_high:
        message = (
            f"Sensor health screening detected {len(issues)} issue(s), including high-severity "
            "physical plausibility violations. Verify instrumentation before attributing membrane fouling."
        )
    elif issues:
        message = (
            f"Sensor health screening detected {len(issues)} medium-severity advisory issue(s). "
            "Review sensor readings alongside process evidence."
        )
    else:
        message = "No sensor plausibility or flatline issues detected in screened records."

    return {
        "status": status,
        "healthy": not has_high,
        "issue_count": len(issues),
        "issues": issues,
        "message": message,
        "physical_action_authorized": False,
    }
