"""Causal, read-only time-series screening for one RO train.

Fixed initial/reference medians detect drift; a trailing median distinguishes
abrupt changes from sustained changes. Neither labels nor relative thresholds
are fault diagnoses, calibrated probabilities or equipment safety limits.
"""
from datetime import datetime
from math import isfinite
from statistics import median
from typing import Any

from src.tools.normalization import normalize_ro_performance

METHOD = "reference_persistence_rolling_median_v1"
MAX_ROWS = 2048
REFERENCE_ROWS = 5
PERSISTENCE = 3
ROLLING_ROWS = 5
METRICS = {
    "permeate_flow": "decrease",
    "recovery_rate_pct": "decrease",
    "salt_passage_pct": "increase",
    "pressure_drop": "increase",
    "specific_energy_consumption": "increase",
    "normalized_permeate_flow": "decrease",
    "normalized_salt_passage_pct": "increase",
}
NOTE = ("Screening signals only; thresholds are relative changes, not equipment limits. "
        "An initial-window reference is not certified healthy. Verify the reference, "
        "units, operating conditions and instrumentation with an engineer. No physical action is authorized.")


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    # Bound arithmetic on malformed inputs; not a plant-specific limit.
    return value if isfinite(value) and 0 <= value <= 1e100 else None


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator <= 0 or numerator > denominator:
        return None
    return 100 * (numerator / denominator)


def _measure(row: dict) -> dict[str, float | None]:
    qf, qp = (_number(row.get(k)) for k in ("feed_flow", "permeate_flow"))
    cf, cp = (_number(row.get(k)) for k in ("feed_tds", "permeate_tds"))
    pf, pc = (_number(row.get(k)) for k in ("feed_pressure", "concentrate_pressure"))
    canonical = _number(row.get("specific_energy_consumption"))
    alias = _number(row.get("specific_energy_kwh_m3"))
    # An explicit alias is accepted only if the canonical value is missing, or
    # both agree; conflicting inputs are withheld rather than silently selected.
    sec = canonical if canonical is not None else alias
    if canonical is not None and alias is not None and abs(canonical-alias) > 1e-6 * max(canonical, alias, 1e-12):
        sec = None
    return {"permeate_flow": qp if qp is not None and (qf is None or qp <= qf) else None,
            "recovery_rate_pct": _ratio(qp, qf), "salt_passage_pct": _ratio(cp, cf),
            "pressure_drop": pf-pc if pf is not None and pc is not None and pf >= pc else None,
            "specific_energy_consumption": sec}


def _delta(value: float | None, baseline: float | None, direction: str) -> float | None:
    if value is None or baseline is None or baseline <= 0:
        return None
    d = (value / baseline - 1) * 100
    if not isfinite(d):
        return None
    return d if direction == "increase" else -d


def _stable(values: list[float | None], warning: float) -> float | None:
    if len(values) < 3 or any(v is None for v in values):
        return None
    baseline = median(values)
    if baseline <= 0:
        return None
    changes = [_delta(v, baseline, "increase") for v in values]
    return baseline if all(v is not None and abs(v) < warning for v in changes) else None


def _rounded(v: float | None) -> float | None:
    return round(v, 5) if v is not None else None


def _screen(metric: str, values: list, times: list[datetime], labels: list[str],
            start: int, baseline: float | None, reference_kind: str,
            cadence: float, warning: float, critical: float) -> dict:
    direction = METRICS[metric]
    result = {"metric": metric, "direction_of_concern": direction,
              "reference_kind": reference_kind, "baseline": _rounded(baseline),
              "status": "unavailable", "latest_change_pct": None,
              "latest_deterioration_pct": None, "current_alert": False,
              "episode_count": 0, "transient_episode_count": 0,
              "recent_events": [], "current_event": None, "series": []}
    if baseline is None or start >= len(values):
        result["reason"] = "Missing, zero or unstable initial reference; or no comparison observations."
        return result
    # Rolling context includes the reference history, but no future readings.
    previous = []
    active = None
    confirmed = []
    transient = 0
    episode_count = 0
    samples = []
    latest_gap = False

    def close(end_reason):
        nonlocal active, transient, episode_count
        if active is None:
            return
        if active["observations"] >= PERSISTENCE:
            episode_count += 1
            confirmed.append({**active, "end_reason": end_reason})
            if len(confirmed) > 5:
                confirmed.pop(0)
        elif end_reason == "returned_below_threshold":
            transient += 1
        active = None

    for i, (v, time, label) in enumerate(zip(values, times, labels)):
        gap = i > 0 and (time-times[i-1]).total_seconds() > 3*cadence
        latest_gap = gap
        if gap:
            close("sampling_gap")
            previous = []
        d = _delta(v, baseline, direction)
        local_ref = _stable(previous[-ROLLING_ROWS:], warning)
        step = _delta(v, local_ref, direction)
        if i >= start:
            if d is None:
                close("missing_measurement")
            elif d >= warning - 1e-9:
                if active is None:
                    active = {"start_timestamp": label, "last_timestamp": label,
                              "confirmed_timestamp": None, "observations": 0,
                              "pattern": ("unknown_onset" if step is None else
                                          "abrupt" if step >= warning - 1e-9 else "sustained_drift"),
                              "peak_deterioration_pct": 0.0, "severity": "warning",
                              "critical_streak": 0}
                active["observations"] += 1
                active["last_timestamp"] = label
                active["peak_deterioration_pct"] = max(active["peak_deterioration_pct"], _rounded(d))
                active["critical_streak"] = active["critical_streak"] + 1 if d >= critical - 1e-9 else 0
                if active["critical_streak"] >= PERSISTENCE:
                    active["severity"] = "critical"
                if active["observations"] == PERSISTENCE:
                    active["confirmed_timestamp"] = label
            else:
                close("returned_below_threshold")
        samples.append({"timestamp": label, "deterioration_pct": _rounded(d),
                        "gap_before": gap, "reference": i < start})
        if v is None:
            previous = []
        else:
            previous = (previous + [v])[-ROLLING_ROWS:]
    latest = _delta(values[-1], baseline, direction)
    result.update(latest_deterioration_pct=_rounded(latest),
                  latest_change_pct=_rounded(latest if direction == "increase" else -latest) if latest is not None else None,
                  series=samples[-90:], episode_count=episode_count,
                  transient_episode_count=transient, recent_events=confirmed,
                  latest_gap_before=latest_gap)
    if latest is None:
        result.update(status="unavailable", reason="Latest measurement unavailable; do not substitute an older reading.")
    elif active is not None and active["observations"] >= PERSISTENCE:
        result.update(status="alert", current_alert=True,
                      current_event={**active, "end_reason": None}, episode_count=episode_count+1)
    elif active is not None:
        result.update(status="pending", current_event={**active, "end_reason": None},
                      reason="Threshold crossed; waiting for consecutive valid observations.")
    else:
        result.update(status="below_threshold", reason="Latest measurement is below the directional screening threshold.")
    return result


def analyze_early_warnings(records: list[dict[str, Any]], *, warning_threshold_pct: float = 5.0,
                           critical_threshold_pct: float = 10.0) -> dict[str, Any]:
    """Scan validated timestamped records. The most recent 2048 rows are scanned;
    reference statistics always come from the initial reference, never future data.
    At least 3 consecutive readings are required for an alert; gaps reset streaks.
    """
    result = {"method": METHOD, "status": "unavailable", "record_count": len(records),
              "scanned_count": 0, "history_truncated": False, "metrics": {},
              "active_metrics": [], "review_metrics": [], "cooccurring_raw_metrics": [],
              "normalization_comparison": "unavailable", "persistence_readings": PERSISTENCE,
              "warning_threshold_pct": warning_threshold_pct, "critical_threshold_pct": critical_threshold_pct,
              "note": NOTE, "physical_action_authorized": False}
    if not (isfinite(warning_threshold_pct) and isfinite(critical_threshold_pct)
            and 0 < warning_threshold_pct < critical_threshold_pct):
        # Do not emit non-finite input thresholds into JSON.
        result.update(warning_threshold_pct=None, critical_threshold_pct=None)
        return {**result, "reason": "Invalid screening thresholds."}
    if len(records) < REFERENCE_ROWS + PERSISTENCE:
        return {**result, "reason": "At least eight timestamped readings are required for this screening."}
    try:
        labels = [str(r["timestamp"]) for r in records]
        times = [datetime.fromisoformat(s.replace("Z", "+00:00")) for s in labels]
        if any(t.utcoffset() is None for t in times) or any(a >= b for a,b in zip(times,times[1:])):
            raise ValueError("invalid ordering")
    except (ValueError, KeyError, TypeError, OverflowError):
        return {**result, "reason": "Require unique, ascending timezone-aware timestamps."}
    normalization = normalize_ro_performance(records, series_limit=MAX_ROWS, include_reference_series=True)
    declared = normalization.get("baseline") is not None
    ref_count = normalization["reference_count"] if declared else REFERENCE_ROWS
    cadence = median((b-a).total_seconds() for a,b in zip(times[:ref_count-1],times[1:ref_count]))
    if any((b-a).total_seconds() > 3*cadence for a,b in zip(times[:ref_count-1],times[1:ref_count])):
        return {**result, "reason": "Reference contains a large sampling gap; choose a contiguous reference."}
    offset = max(0, len(records)-MAX_ROWS)
    start = max(0, ref_count-offset)
    recent = records[offset:]
    result.update(scanned_count=len(recent), history_truncated=bool(offset),
                  reference_count=ref_count, reference_start=labels[0], reference_end=labels[ref_count-1],
                  nominal_interval_seconds=cadence, reference_kind="declared" if declared else "initial_window")
    measured = [_measure(r) for r in recent]
    ref_measured = [_measure(r) for r in records[:ref_count]]
    for metric in list(METRICS)[:5]:
        base = _stable([r[metric] for r in ref_measured], warning_threshold_pct)
        result["metrics"][metric] = _screen(metric, [r[metric] for r in measured], times[offset:], labels[offset:],
                                             start, base, result["reference_kind"], cadence, warning_threshold_pct, critical_threshold_pct)
    if declared:
        series = normalization["series"]
        for metric, key, bkey in (("normalized_permeate_flow", "normalized_flow_m3_h", "normalized_permeate_flow_m3_h"),
                                   ("normalized_salt_passage_pct", "normalized_salt_passage_pct", "normalized_salt_passage_pct")):
            # Normalization provides a screened declared reference and aligned
            # missing-value markers. Do not infer values for excluded readings.
            ref_values = normalization.get("reference_series", {}).get(bkey, [])
            base = _stable(ref_values, warning_threshold_pct)
            result["metrics"][metric] = _screen(metric, [_number(r.get(key)) for r in series], times[offset:], labels[offset:],
                                                 start, base, "declared_normalized", cadence, warning_threshold_pct, critical_threshold_pct)
    metrics = result["metrics"]
    result["active_metrics"] = [k for k,v in metrics.items() if v["current_alert"]]
    result["review_metrics"] = [k for k,v in metrics.items() if v["status"] in ("alert", "pending")]
    raw_active = [k for k in result["active_metrics"] if not k.startswith("normalized_")]
    if len(raw_active) >= 2:
        result["cooccurring_raw_metrics"] = raw_active
    raw, corrected = metrics.get("permeate_flow", {}), metrics.get("normalized_permeate_flow", {})
    if raw.get("current_alert") and corrected.get("status") == "below_threshold":
        result["normalization_comparison"] = "raw_flow_alert_not_supported_by_normalized_flow"
    elif corrected.get("current_alert") and raw.get("status") == "below_threshold":
        result["normalization_comparison"] = "normalized_flow_alert_not_visible_in_raw_flow"
    elif corrected.get("status") in ("alert", "pending", "below_threshold") and raw.get("status") in ("alert", "pending", "below_threshold"):
        result["normalization_comparison"] = "both_available_review_together"
    usable = any(v["status"] != "unavailable" for v in metrics.values())
    result["status"] = "available" if usable else "unavailable"
    result["reason"] = ("Consecutive-reading screening completed; review alerts and missing measurements." if usable else "No metric has a usable reference and current reading.")
    return result


def early_warning_summary(result: dict | None) -> str | None:
    if not result:
        return None
    names = ", ".join(result.get("review_metrics", []))
    ended = [k for k,v in result.get("metrics", {}).items() if v.get("recent_events")]
    if not names and not ended:
        return None
    text = f"Additional temporal screening flags {names} for review; these are not confirmed faults." if names else "Temporal screening recorded historical episodes; check current status and data availability for each metric."
    if ended:
        text += " Previously sustained episodes in the scanned history: " + ", ".join(ended) + ". Episodes ended by missing data or gaps do not prove recovery."
    if result.get("normalization_comparison") == "raw_flow_alert_not_supported_by_normalized_flow":
        text += " The observed flow alert is not supported by normalized flow; investigate operating-condition effects before inferring membrane degradation."
    return text
