"""ASTM D4516-style Reverse Osmosis performance normalization."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

UNITS = "bar;m3/h;mg/L;C"
REQUIRED_FIELDS = (
    "timestamp",
    "feed_pressure",
    "concentrate_pressure",
    "permeate_pressure",
    "feed_flow",
    "permeate_flow",
    "concentrate_flow",
    "feed_tds",
    "permeate_tds",
    "temperature",
    "normalization_reference",
    "normalization_units",
)
_LOW_TDS_COEFF = 0.0007014
_HIGH_A = 0.000812933935
_HIGH_B = 7.37738e-10
_TDS_BOUNDARY = 20000.0
_TEMP_MIN_C = 1.0
_TEMP_MAX_C = 45.0
_REF_TEMP_TOL_C = 1.0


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


def _to_ref_flag(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    num = _to_finite_float(value)
    if num is None or num not in (0.0, 1.0):
        return None
    return int(num)


def temperature_correction_factor(temp_c: float) -> float:
    """Compute ASTM D4516-style TCF within screening range (1-45 C)."""
    t = _to_finite_float(temp_c)
    if t is None or t < _TEMP_MIN_C or t > _TEMP_MAX_C:
        raise ValueError(f"Temperature {temp_c!r} is outside screening range [{_TEMP_MIN_C}, {_TEMP_MAX_C}] C.")
    if t == 25.0:
        return 1.0
    coeff = 2640.0 if t >= 25.0 else 3020.0
    return math.exp(coeff * (1.0 / 298.0 - 1.0 / (273.0 + t)))


def osmotic_pressure_bar(tds_mg_l: float, temp_c: float) -> float:
    """Estimate osmotic pressure (bar) with smooth transition at 20,000 mg/L."""
    tds = _to_finite_float(tds_mg_l)
    t = _to_finite_float(temp_c)
    if tds is None or tds < 0 or t is None:
        raise ValueError("Invalid TDS or temperature for osmotic pressure.")
    tf = (t + 320.0) / 345.0
    if tds < _TDS_BOUNDARY:
        return _LOW_TDS_COEFF * tds * tf
    dx = tds - _TDS_BOUNDARY
    return (_LOW_TDS_COEFF * _TDS_BOUNDARY + _HIGH_A * dx + _HIGH_B * dx * dx) * tf


def _unavailable(
    reason: str,
    missing_fields: list[str] | None = None,
    validation_errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "status": "unavailable",
        "reason": reason,
        "missing_fields": missing_fields or [],
        "validation_errors": validation_errors or [],
        "valid_record_count": 0,
        "reference_conditions": None,
        "latest": None,
        "delta_pct": {},
        "differential_pressure_comparable": False,
        "series": [],
        "units": UNITS,
        "physical_action_authorized": False,
    }


def _parse_strict_iso_timestamp(value: Any) -> datetime | None:
    text = str(value).strip()
    if not text or ("-" not in text and "/" not in text):
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _validate_mass_balance_and_bounds(
    nums: dict[str, float],
    *,
    mass_balance_rel_tol: float = 0.05,
    mass_balance_abs_tol: float = 1.0,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if nums["feed_pressure"] < 0 or nums["concentrate_pressure"] < 0 or nums["permeate_pressure"] < 0:
        errors.append({"code": "negative_pressure", "message": "Pressures must be non-negative."})
    if nums["feed_pressure"] < nums["permeate_pressure"]:
        errors.append({"code": "inverted_pressure", "message": "Feed pressure must be >= permeate pressure."})
    if nums["permeate_flow"] > nums["feed_flow"]:
        errors.append({"code": "permeate_exceeds_feed_flow", "message": "Permeate flow exceeds feed flow."})
    q_sum = nums["permeate_flow"] + nums["concentrate_flow"]
    tol = max(float(mass_balance_abs_tol), float(mass_balance_rel_tol) * nums["feed_flow"])
    if abs(nums["feed_flow"] - q_sum) > tol:
        errors.append(
            {
                "code": "mass_balance_violation",
                "message": (
                    f"Flow mass balance violation: feed={nums['feed_flow']:.2f}, "
                    f"permeate+concentrate={q_sum:.2f}, tolerance={tol:.2f}."
                ),
            }
        )
    return errors


def _parse_row(
    row: dict[str, Any],
    *,
    mass_balance_rel_tol: float = 0.05,
    mass_balance_abs_tol: float = 1.0,
) -> dict[str, Any] | None:
    if not isinstance(row, dict):
        return None
    units = str(row.get("normalization_units", "")).strip()
    if units != UNITS:
        return None

    nums = {}
    for key in (
        "feed_pressure",
        "concentrate_pressure",
        "permeate_pressure",
        "feed_flow",
        "permeate_flow",
        "concentrate_flow",
        "feed_tds",
        "permeate_tds",
        "temperature",
    ):
        val = _to_finite_float(row.get(key))
        if val is None:
            return None
        nums[key] = val

    if nums["feed_pressure"] <= 0 or nums["feed_flow"] <= 0 or nums["permeate_flow"] < 0:
        return None
    if nums["concentrate_flow"] < nums["permeate_flow"] and nums["concentrate_flow"] <= 1.0:
        return None
    if nums["feed_tds"] <= 0 or nums["permeate_tds"] < 0 or nums["permeate_tds"] >= nums["feed_tds"]:
        return None
    if nums["temperature"] < _TEMP_MIN_C or nums["temperature"] > _TEMP_MAX_C:
        return None
    if _validate_mass_balance_and_bounds(
        nums,
        mass_balance_rel_tol=mass_balance_rel_tol,
        mass_balance_abs_tol=mass_balance_abs_tol,
    ):
        return None

    tcf = temperature_correction_factor(nums["temperature"])
    dp_bar = nums["feed_pressure"] - nums["concentrate_pressure"]
    if dp_bar < 0:
        return None

    avg_fc_pressure = 0.5 * (nums["feed_pressure"] + nums["concentrate_pressure"])
    recovery = nums["permeate_flow"] / nums["feed_flow"]
    if 0.0 < recovery < 1.0:
        avg_fc_tds = nums["feed_tds"] * math.log(1.0 / (1.0 - recovery)) / recovery
    else:
        avg_fc_tds = nums["feed_tds"]
    pi_fc = osmotic_pressure_bar(max(avg_fc_tds, 0.0), nums["temperature"])
    pi_p = osmotic_pressure_bar(nums["permeate_tds"], nums["temperature"])
    ndp = avg_fc_pressure - nums["permeate_pressure"] - (pi_fc - pi_p)
    if ndp <= 0:
        return None

    salt_passage_pct = (nums["permeate_tds"] / nums["feed_tds"]) * 100.0
    return {
        "timestamp": str(row.get("timestamp", "")),
        **nums,
        "tcf": tcf,
        "differential_pressure_bar": dp_bar,
        "avg_fc_tds_mg_l": avg_fc_tds,
        "net_driving_pressure_bar": ndp,
        "salt_passage_pct": salt_passage_pct,
    }


def _relative_delta_pct(latest: float | None, baseline: float | None) -> float | None:
    if latest is None or baseline is None or baseline == 0.0:
        return None
    return ((latest - baseline) / baseline) * 100.0


def normalize_ro_performance(
    records: list[dict[str, Any]] | None,
    *,
    series_limit: int | None = None,
    include_reference_series: bool = False,
    mass_balance_rel_tol: float = 0.05,
    mass_balance_abs_tol: float = 1.0,
) -> dict[str, Any]:
    """Normalize RO permeate flow and salt passage relative to baseline."""
    if not records:
        return _unavailable("No operational records provided.")

    sample_keys = set().union(*(r.keys() for r in records if isinstance(r, dict)))
    missing = [f for f in REQUIRED_FIELDS if f not in sample_keys]
    if missing:
        return _unavailable("Required normalization fields are missing.", missing_fields=missing)

    raw_timestamps = [str(r.get("timestamp", "")).strip() for r in records]
    parsed_dts = [_parse_strict_iso_timestamp(t) for t in raw_timestamps]
    if any(dt is None for dt in parsed_dts):
        return _unavailable(
            "Invalid timestamp format detected; strict ISO-8601 date/time values are required.",
            validation_errors=[
                {"code": "invalid_timestamp", "message": f"Unparseable timestamp: {t!r}"}
                for t, dt in zip(raw_timestamps, parsed_dts)
                if dt is None
            ][:5],
        )
    if len(set(parsed_dts)) != len(parsed_dts):
        return _unavailable("Duplicate timestamps detected; normalization requires unique timestamps.")
    if parsed_dts != sorted(parsed_dts):
        return _unavailable("Timestamps are not sorted chronologically.")

    ref_flags = [_to_ref_flag(r.get("normalization_reference")) for r in records]
    if any(f is None for f in ref_flags):
        return _unavailable("Invalid normalization_reference flag values.")
    ref_indices = [i for i, f in enumerate(ref_flags) if f == 1]
    if len(ref_indices) < 3 or ref_indices == list(range(len(records))):
        return _unavailable("Invalid normalization reference selection.")
    if ref_indices != list(range(ref_indices[0], ref_indices[-1] + 1)):
        return _unavailable("Normalization reference rows must be contiguous.")

    # Check mass balance & pressure bounds explicitly on reference rows so caller gets structured errors
    ref_errors: list[dict[str, Any]] = []
    for i in ref_indices:
        row = records[i]
        if isinstance(row, dict):
            nums = {
                k: _to_finite_float(row.get(k))
                for k in ("feed_pressure", "concentrate_pressure", "permeate_pressure", "feed_flow", "permeate_flow", "concentrate_flow")
            }
            if all(v is not None for v in nums.values()):
                ref_errors.extend(
                    _validate_mass_balance_and_bounds(
                        {k: float(v) for k, v in nums.items() if v is not None},
                        mass_balance_rel_tol=mass_balance_rel_tol,
                        mass_balance_abs_tol=mass_balance_abs_tol,
                    )
                )
    if ref_errors:
        return _unavailable(
            "Reference rows failed physical mass-balance or pressure/flow bounds validation.",
            validation_errors=ref_errors[:5],
        )

    parsed = [
        _parse_row(
            r,
            mass_balance_rel_tol=mass_balance_rel_tol,
            mass_balance_abs_tol=mass_balance_abs_tol,
        )
        for r in records
    ]
    ref_rows = [parsed[i] for i in ref_indices]
    if any(r is None for r in ref_rows):
        return _unavailable("One or more normalization reference rows are invalid.")

    ref_temps = [r["temperature"] for r in ref_rows if r is not None]
    if max(ref_temps) - min(ref_temps) > _REF_TEMP_TOL_C:
        return _unavailable("Normalization reference window is not sufficiently stable.")

    ref_flow = sum(r["permeate_flow"] for r in ref_rows) / len(ref_rows)
    ref_feed_flow = sum(r["feed_flow"] for r in ref_rows) / len(ref_rows)
    ref_ndp = sum(r["net_driving_pressure_bar"] for r in ref_rows) / len(ref_rows)
    ref_tcf = sum(r["tcf"] for r in ref_rows) / len(ref_rows)
    ref_dp = sum(r["differential_pressure_bar"] for r in ref_rows) / len(ref_rows)
    ref_temp = sum(ref_temps) / len(ref_temps)
    ref_sp = sum(r["salt_passage_pct"] for r in ref_rows) / len(ref_rows)
    ref_feed_tds = sum(r["feed_tds"] for r in ref_rows) / len(ref_rows)
    ref_perm_tds = sum(r["permeate_tds"] for r in ref_rows) / len(ref_rows)

    series: list[dict[str, Any]] = []
    valid_count = 0
    for row in parsed:
        if row is None:
            series.append({"timestamp": None, "normalized_flow_m3_h": None})
            continue
        valid_count += 1
        flow_driving = ref_ndp
        npf = row["permeate_flow"] * (ref_ndp / row["net_driving_pressure_bar"]) * (ref_tcf / row["tcf"])
        nsp = (
            row["salt_passage_pct"]
            * (row["net_driving_pressure_bar"] / ref_ndp)
            * (row["tcf"] / ref_tcf)
        )
        n_perm_tds = (
            row["permeate_tds"]
            * (row["net_driving_pressure_bar"] / ref_ndp)
            * (row["tcf"] / ref_tcf)
        )
        series.append(
            {
                "timestamp": row["timestamp"],
                "permeate_flow_m3_h": row["permeate_flow"],
                "normalized_flow_m3_h": npf,
                "normalized_permeate_flow_m3_h": npf,
                "normalized_salt_passage_pct": nsp,
                "normalized_permeate_tds_mg_l": n_perm_tds,
                "net_driving_pressure_bar": row["net_driving_pressure_bar"],
                "flow_driving_pressure_bar": flow_driving,
                "differential_pressure_bar": row["differential_pressure_bar"],
                "tcf": row["tcf"],
            }
        )

    latest_parsed = parsed[-1]
    latest = series[-1] if latest_parsed is not None else None
    dp_comparable = False
    if latest_parsed is not None and ref_feed_flow > 0:
        flow_diff = abs(latest_parsed["feed_flow"] - ref_feed_flow) / ref_feed_flow
        temp_diff = abs(latest_parsed["temperature"] - ref_temp)
        dp_comparable = flow_diff <= 0.05 and temp_diff <= 2.0

    status = "available" if valid_count == len(parsed) else "partial"
    delta_pct: dict[str, float | None] = {}
    if latest is not None:
        delta_pct = {
            "permeate_flow_m3_h": _relative_delta_pct(latest["permeate_flow_m3_h"], ref_flow),
            "normalized_permeate_flow_m3_h": _relative_delta_pct(latest["normalized_permeate_flow_m3_h"], ref_flow),
            "normalized_salt_passage_pct": _relative_delta_pct(latest["normalized_salt_passage_pct"], ref_sp),
            "differential_pressure_bar": _relative_delta_pct(latest["differential_pressure_bar"], ref_dp),
            "observed_differential_pressure_bar": _relative_delta_pct(latest["differential_pressure_bar"], ref_dp),
        }

    reference_series = {
        "normalized_permeate_flow_m3_h": [
            series[i]["normalized_permeate_flow_m3_h"] for i in ref_indices
        ],
        "normalized_salt_passage_pct": [
            series[i]["normalized_salt_passage_pct"] for i in ref_indices
        ],
    }
    baseline = {
        "permeate_flow_m3_h": ref_flow,
        "normalized_permeate_flow_m3_h": ref_flow,
        "normalized_salt_passage_pct": ref_sp,
        "differential_pressure_bar": ref_dp,
        "feed_flow_m3_h": ref_feed_flow,
        "temperature_c": ref_temp,
    }
    payload = {
        "status": status,
        "method": "filmtec_reference_screening_v1",
        "record_count": len(parsed),
        "reference_count": len(ref_indices),
        "reason": "Normalized RO performance calculated." if status == "available" else "Some rows failed normalization validation.",
        "missing_fields": [],
        "valid_record_count": valid_count,
        "units": UNITS,
        "baseline": baseline,
        "reference_conditions": {
            "permeate_flow_m3_h": ref_flow,
            "feed_flow_m3_h": ref_feed_flow,
            "net_driving_pressure_bar": ref_ndp,
            "temperature_c": ref_temp,
            "tcf": ref_tcf,
            "differential_pressure_bar": ref_dp,
            "feed_tds_mg_l": ref_feed_tds,
            "permeate_tds_mg_l": ref_perm_tds,
            "salt_passage_pct": ref_sp,
        },
        "latest": latest,
        "delta_pct": delta_pct,
        "differential_pressure_comparable": dp_comparable,
        "series": series[-series_limit:] if (series_limit is not None and series_limit > 0) else series,
    }
    if include_reference_series:
        payload["reference_series"] = reference_series
    return payload


def normalization_summary(result: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return compact summary dict when latest normalized point is valid."""
    if not isinstance(result, dict) or result.get("latest") is None:
        return None
    if result.get("status") not in ("available", "partial"):
        return None
    latest = result["latest"]
    deltas = result.get("delta_pct") or {}
    return {
        "status": result["status"],
        "normalized_permeate_flow_m3_h": latest.get("normalized_permeate_flow_m3_h"),
        "normalized_salt_passage_pct": latest.get("normalized_salt_passage_pct"),
        "delta_pct_raw_flow": deltas.get("permeate_flow_m3_h"),
        "delta_pct_normalized_flow": deltas.get("normalized_permeate_flow_m3_h"),
        "differential_pressure_comparable": result.get("differential_pressure_comparable", False),
    }


def normalization_context(result: dict[str, Any] | None) -> dict[str, Any]:
    """Build advisory context without authorizing physical plant control."""
    if not isinstance(result, dict) or result.get("status") not in ("available", "partial"):
        return {
            "comparison": "unavailable",
            "message": "Normalized RO performance is unavailable; verify sensor data quality.",
            "verification_required": True,
            "physical_action_authorized": False,
        }
    deltas = result.get("delta_pct") or {}
    raw_delta = deltas.get("permeate_flow_m3_h")
    norm_delta = deltas.get("normalized_permeate_flow_m3_h")
    if raw_delta is None or norm_delta is None:
        comparison = "unavailable"
    elif raw_delta <= -5.0 and abs(norm_delta) < 3.0:
        comparison = "raw_decline_not_supported_after_normalization"
    elif norm_delta <= -5.0 and raw_delta > -5.0:
        comparison = "normalized_decline_not_visible_in_raw_flow"
    else:
        comparison = "consistent_or_inconclusive"

    messages = {
        "raw_decline_not_supported_after_normalization": (
            "Normalized permeate flow does not confirm the raw decline; "
            "do not infer membrane degradation from raw flow alone."
        ),
        "normalized_decline_not_visible_in_raw_flow": (
            "Normalized permeate flow declined even though raw flow appears stable; "
            "perform engineering verification before any action."
        ),
        "consistent_or_inconclusive": (
            "Normalized comparison is consistent with raw trend or inconclusive; "
            "verify operating conditions and chemistry before acting."
        ),
        "unavailable": (
            "Normalized RO performance is unavailable; verify sensor data quality."
        ),
    }
    return {
        "comparison": comparison,
        "message": messages.get(comparison, messages["unavailable"]),
        "verification_required": True,
        "physical_action_authorized": False,
    }


def assess_cip_readiness(
    normalization: dict[str, Any] | None,
    *,
    sensor_health: dict[str, Any] | None = None,
    upstream_origin_stage: str | None = None,
    temporal_scope: str = "time_series",
) -> dict[str, Any]:
    """Assess advisory CIP readiness without ever authorizing automatic CIP commands.

    Statuses:
        - data_quality_blocked
        - insufficient_evidence
        - alternative_causes
        - sufficient_for_review
    """
    if isinstance(sensor_health, dict) and sensor_health.get("healthy") is False:
        return {
            "status": "data_quality_blocked",
            "reason": "Essential sensors failed physical plausibility or finiteness checks.",
            "recommended_next_step": "Verify instrumentation and resolve sensor-health findings before CIP review.",
            "physical_action_authorized": False,
        }
    if temporal_scope == "snapshot" or not isinstance(normalization, dict) or normalization.get("status") not in ("available", "partial"):
        return {
            "status": "insufficient_evidence",
            "reason": "Normalized time-series evidence is unavailable or limited to a single snapshot.",
            "recommended_next_step": "Collect a chronologically ordered baseline and operating window.",
            "physical_action_authorized": False,
        }
    deltas = normalization.get("delta_pct") or {}
    raw_d = _to_finite_float(deltas.get("permeate_flow_m3_h"))
    norm_d = _to_finite_float(deltas.get("normalized_permeate_flow_m3_h"))
    if raw_d is not None and norm_d is not None and raw_d <= -5.0 and abs(norm_d) <= 3.0:
        return {
            "status": "alternative_causes",
            "reason": "Raw flow decline is not confirmed after normalization (likely cooling/pressure shift).",
            "recommended_next_step": "Do not schedule CIP yet; verify feed temperature and pressure conditions.",
            "physical_action_authorized": False,
        }
    if upstream_origin_stage in {"intake", "pretreatment_dmf_sdi", "cartridge_filters"}:
        return {
            "status": "alternative_causes",
            "reason": f"Primary anomaly originates upstream at '{upstream_origin_stage}'.",
            "recommended_next_step": "Inspect pretreatment, SDI 15, and cartridge filter ΔP before RO cleaning.",
            "physical_action_authorized": False,
        }
    return {
        "status": "sufficient_for_review",
        "reason": "Normalized performance evidence supports human engineering CIP review.",
        "recommended_next_step": "Conduct qualified RO engineer sign-off and lab verification before CIP.",
        "physical_action_authorized": False,
    }
