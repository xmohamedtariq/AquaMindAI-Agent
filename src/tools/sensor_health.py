"""Sensor health and physical plausibility screening for RO datasets.

Runs BEFORE attributing membrane fouling or scheduling cleaning so faulty,
frozen, or physically impossible instrument readings are surfaced first.
Every finding carries classification (invalid / suspicious / out_of_range /
valid_unusual), severity, explanation, and source.
Never authorizes physical plant control.
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "timestamp": ("timestamp", "datetime", "date", "time", "shift_time"),
    "differential_pressure_bar": ("differential_pressure_bar", "differential_pressure", "dp_bar", "delta_p_bar", "pressure_drop"),
    "permeate_flow_m3_h": ("permeate_flow_m3_h", "permeate_flow", "product_flow", "flow_m3_h"),
    "feed_flow_m3_h": ("feed_flow_m3_h", "feed_flow"),
    "recovery_pct": ("recovery_pct", "recovery_rate_pct", "recovery", "recovery_percent"),
    "feed_pressure_bar": ("feed_pressure_bar", "feed_pressure", "pressure_bar"),
    "feed_temp_c": ("feed_temp_c", "temperature_c", "temperature", "temp_c", "temp"),
    "permeate_tds_mg_l": ("permeate_tds_mg_l", "permeate_tds", "permeate_cond_us_cm"),
    "feed_tds_mg_l": ("feed_tds_mg_l", "feed_tds", "conductivity_us_cm", "tds"),
    "turbidity_ntu": ("turbidity_ntu", "turbidity"),
    "sdi_15": ("sdi_15", "sdi15", "sdi"),
    "cartridge_dp_bar": ("cartridge_dp_bar", "cartridge_dp", "cf_dp"),
}

_FLATLINE_FIELDS = (
    "permeate_flow_m3_h",
    "feed_pressure_bar",
    "differential_pressure_bar",
    "permeate_tds_mg_l",
)

_NON_NEGATIVE_FIELDS = (
    "permeate_flow_m3_h",
    "feed_flow_m3_h",
    "feed_pressure_bar",
    "permeate_tds_mg_l",
    "feed_tds_mg_l",
    "turbidity_ntu",
    "sdi_15",
    "cartridge_dp_bar",
)

DEFAULT_SENSOR_LIMITS: dict[str, tuple[float, float]] = {
    "feed_temp_c": (1.0, 45.0),
    "feed_pressure_bar": (0.0, 85.0),
    "differential_pressure_bar": (0.0, 10.0),
    "recovery_pct": (0.0, 100.0),
    "turbidity_ntu": (0.0, 100.0),
    "sdi_15": (0.0, 6.67),
    "cartridge_dp_bar": (0.0, 5.0),
}

_JUMP_THRESHOLDS: dict[str, float] = {
    "feed_temp_c": 8.0,
    "differential_pressure_bar": 1.5,
    "feed_pressure_bar": 12.0,
    "turbidity_ntu": 15.0,
}

FINDING_CLASSIFICATIONS = frozenset({"invalid", "suspicious", "out_of_range", "valid_unusual"})


def _to_finite_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return num


def _is_non_finite_numeric(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, str) and not value.strip():
        return False
    try:
        num = float(value)
    except (TypeError, ValueError):
        return False
    return not math.isfinite(num)


def _read_raw(record: dict[str, Any], canonical: str) -> Any:
    for key in _FIELD_ALIASES.get(canonical, (canonical,)):
        if key in record and record[key] is not None:
            return record[key]
    return None


def _read_field(record: dict[str, Any], canonical: str) -> float | None:
    return _to_finite_float(_read_raw(record, canonical))


def _parse_timestamp(value: Any) -> datetime | None:
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _issue(
    *,
    code: str,
    classification: str,
    severity: str,
    field: str,
    message: str,
    count: int = 1,
    sample_indices: list[int] | None = None,
    source: str = "sensor_health_engine",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "code": code,
        "classification": classification,
        "severity": severity,
        "field": field,
        "count": count,
        "message": message,
        "source": source,
    }
    if sample_indices is not None:
        item["sample_indices"] = sample_indices[:5]
    if extra:
        item.update(extra)
    return item


def screen_sensor_health(
    records: list[dict[str, Any]] | None,
    *,
    flatline_min_count: int = 5,
    limits: dict[str, tuple[float, float]] | None = None,
    missing_interval_threshold: float = 0.25,
) -> dict[str, Any]:
    """Screen RO telemetry records for invalid, suspicious, out-of-range, and flatline anomalies."""
    if not records or not isinstance(records, list):
        return {
            "status": "unavailable",
            "healthy": False,
            "score": 0,
            "issue_count": 0,
            "issues": [],
            "classification_counts": {},
            "message": "No sensor records available for plausibility screening.",
            "physical_action_authorized": False,
        }

    active_limits = {**DEFAULT_SENSOR_LIMITS, **(limits or {})}
    issues: list[dict[str, Any]] = []
    min_flatline = max(2, int(flatline_min_count))

    neg_dp_indices: list[int] = []
    perm_gt_feed_indices: list[int] = []
    bad_recovery_indices: list[int] = []
    non_finite_indices: dict[str, list[int]] = {}
    neg_field_indices: dict[str, list[int]] = {}
    oor_indices: dict[str, list[int]] = {}
    invalid_ts_indices: list[int] = []
    parsed_ts: list[tuple[int, datetime]] = []

    dict_rows = [r for r in records if isinstance(r, dict)]
    total_rows = len(dict_rows)

    for idx, row in enumerate(records):
        if not isinstance(row, dict):
            continue

        # Non-finite values (NaN / Inf)
        for field in _FIELD_ALIASES:
            if field == "timestamp":
                continue
            raw_v = _read_raw(row, field)
            if _is_non_finite_numeric(raw_v):
                non_finite_indices.setdefault(field, []).append(idx)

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

        for field in _NON_NEGATIVE_FIELDS:
            val = _read_field(row, field)
            if val is not None and val < 0.0:
                neg_field_indices.setdefault(field, []).append(idx)

        for field, (lo, hi) in active_limits.items():
            if field == "recovery_pct":
                continue
            val = _read_field(row, field)
            if val is not None and (val < lo or val > hi):
                if not (field == "differential_pressure_bar" and val < 0.0):
                    oor_indices.setdefault(field, []).append(idx)

        ts_raw = _read_raw(row, "timestamp")
        if ts_raw is not None and str(ts_raw).strip() != "":
            dt = _parse_timestamp(ts_raw)
            if dt is None:
                invalid_ts_indices.append(idx)
            else:
                parsed_ts.append((idx, dt))

    if neg_dp_indices:
        issues.append(
            _issue(
                code="negative_differential_pressure",
                classification="invalid",
                severity="high",
                field="differential_pressure_bar",
                count=len(neg_dp_indices),
                sample_indices=neg_dp_indices,
                message=(
                    f"Detected {len(neg_dp_indices)} record(s) with negative differential pressure "
                    "(differential_pressure_bar < 0.0). Verify pressure transmitter calibration before "
                    "attributing fouling."
                ),
            )
        )

    if perm_gt_feed_indices:
        issues.append(
            _issue(
                code="permeate_exceeds_feed_flow",
                classification="invalid",
                severity="high",
                field="permeate_flow_m3_h",
                count=len(perm_gt_feed_indices),
                sample_indices=perm_gt_feed_indices,
                message=(
                    f"Detected {len(perm_gt_feed_indices)} record(s) where permeate flow exceeds "
                    "feed flow (mass balance violation). Check flowmeter calibration and tag mapping."
                ),
            )
        )

    if bad_recovery_indices:
        issues.append(
            _issue(
                code="impossible_recovery_pct",
                classification="invalid",
                severity="medium",
                field="recovery_pct",
                count=len(bad_recovery_indices),
                sample_indices=bad_recovery_indices,
                message=(
                    f"Detected {len(bad_recovery_indices)} record(s) with recovery outside (0%, 100%). "
                    "Verify recovery calculation inputs."
                ),
            )
        )

    for field, idxs in non_finite_indices.items():
        issues.append(
            _issue(
                code="non_finite_value",
                classification="invalid",
                severity="high",
                field=field,
                count=len(idxs),
                sample_indices=idxs,
                message=f"Detected {len(idxs)} NaN/Inf reading(s) in '{field}'.",
            )
        )

    for field, idxs in neg_field_indices.items():
        issues.append(
            _issue(
                code="negative_physical_value",
                classification="invalid",
                severity="high",
                field=field,
                count=len(idxs),
                sample_indices=idxs,
                message=f"Detected {len(idxs)} physically invalid negative value(s) in '{field}'.",
            )
        )

    for field, idxs in oor_indices.items():
        lo, hi = active_limits[field]
        issues.append(
            _issue(
                code="out_of_range_value",
                classification="out_of_range",
                severity="medium",
                field=field,
                count=len(idxs),
                sample_indices=idxs,
                message=f"Detected {len(idxs)} reading(s) in '{field}' outside configured range [{lo}, {hi}].",
            )
        )

    if invalid_ts_indices:
        issues.append(
            _issue(
                code="invalid_timestamp",
                classification="invalid",
                severity="medium",
                field="timestamp",
                count=len(invalid_ts_indices),
                sample_indices=invalid_ts_indices,
                message=f"Detected {len(invalid_ts_indices)} unparseable timestamp(s).",
            )
        )

    if len(parsed_ts) >= 2:
        ts_values = [dt for _, dt in parsed_ts]
        dup_count = len(ts_values) - len(set(ts_values))
        if dup_count > 0:
            issues.append(
                _issue(
                    code="duplicate_timestamps",
                    classification="suspicious",
                    severity="medium",
                    field="timestamp",
                    count=dup_count,
                    message=f"Detected {dup_count} duplicate timestamp(s); trends require unique time points.",
                )
            )
        if ts_values != sorted(ts_values):
            issues.append(
                _issue(
                    code="out_of_order_timestamps",
                    classification="suspicious",
                    severity="medium",
                    field="timestamp",
                    count=1,
                    message="Timestamps are not in chronological order.",
                )
            )

    # Flatline check
    for field in _FLATLINE_FIELDS:
        non_null_values = [
            val
            for row in dict_rows
            for val in (_read_field(row, field),)
            if val is not None
        ]
        if len(non_null_values) >= min_flatline:
            tail = non_null_values[-min_flatline:]
            if len(set(tail)) == 1:
                issues.append(
                    _issue(
                        code="sensor_flatline",
                        classification="suspicious",
                        severity="medium",
                        field=field,
                        count=min_flatline,
                        extra={"constant_value": tail[0]},
                        message=(
                            f"Last {min_flatline} non-null readings for '{field}' are identical "
                            f"({tail[0]}). Possible frozen sensor or stale historian feed."
                        ),
                    )
                )

    # Sudden abnormal jump check (classified as valid_unusual unless impossible)
    if total_rows >= 2:
        for field, max_step in _JUMP_THRESHOLDS.items():
            vals = [_read_field(r, field) for r in dict_rows]
            jumps: list[int] = []
            for i in range(1, len(vals)):
                if vals[i] is not None and vals[i - 1] is not None:
                    if abs(vals[i] - vals[i - 1]) >= max_step:
                        jumps.append(i)
            if jumps:
                issues.append(
                    _issue(
                        code="sudden_step_jump",
                        classification="valid_unusual",
                        severity="low",
                        field=field,
                        count=len(jumps),
                        sample_indices=jumps,
                        message=(
                            f"Detected {len(jumps)} abrupt step change(s) >= {max_step} in '{field}'. "
                            "Confirm whether event reflects real process upset or sensor glitch."
                        ),
                    )
                )

    # Excessive missing intervals on present fields
    if total_rows >= 4:
        for field in _FLATLINE_FIELDS:
            present_any = any(any(a in r for a in _FIELD_ALIASES.get(field, (field,))) for r in dict_rows)
            if not present_any:
                continue
            missing_n = sum(1 for r in dict_rows if _read_field(r, field) is None)
            ratio = missing_n / total_rows
            if ratio > missing_interval_threshold:
                issues.append(
                    _issue(
                        code="excessive_missing_intervals",
                        classification="suspicious",
                        severity="medium",
                        field=field,
                        count=missing_n,
                        message=(
                            f"Field '{field}' is missing in {missing_n}/{total_rows} rows ({ratio * 100:.0f}%), "
                            f"exceeding threshold ({missing_interval_threshold * 100:.0f}%)."
                        ),
                    )
                )

    counts: dict[str, int] = {}
    for item in issues:
        cls = item["classification"]
        counts[cls] = counts.get(cls, 0) + 1

    has_high = any(item["severity"] == "high" for item in issues)
    penalty = sum(30 if i["severity"] == "high" else (12 if i["severity"] == "medium" else 4) for i in issues)
    score = max(0, 100 - penalty)
    status = "issues_detected" if issues else "ok"

    if has_high:
        message = (
            f"Sensor health screening detected {len(issues)} issue(s), including high-severity "
            "physical plausibility violations. Verify instrumentation before attributing membrane fouling."
        )
    elif issues:
        message = (
            f"Sensor health screening detected {len(issues)} advisory issue(s). "
            "Review sensor readings alongside process evidence."
        )
    else:
        message = "No sensor plausibility or flatline issues detected in screened records."

    return {
        "status": status,
        "healthy": not has_high,
        "score": score,
        "issue_count": len(issues),
        "issues": issues,
        "classification_counts": counts,
        "message": message,
        "physical_action_authorized": False,
    }
