"""Read-only RO telemetry stream simulator for live demos and integration testing.

Generates reproducible synthetic RO operating windows in ASTM D4516-compatible
units. Never connects to plant SCADA/PLC and never authorizes physical control.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from src.tools.early_warning import analyze_early_warnings
from src.tools.normalization import (
    UNITS,
    normalize_ro_performance,
    osmotic_pressure_bar,
    temperature_correction_factor,
)
from src.tools.sensor_health import screen_sensor_health
from src.tools.work_order import estimate_roi_from_normalization

SUPPORTED_SCENARIOS = ("normal", "cooling_shift", "fouling_drift", "sensor_flatline")

_BASE_TIME = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
_REF_TEMP_C = 25.0
_REF_FEED_FLOW = 100.0
_REF_PERM_FLOW = 45.0
_REF_FEED_TDS = 35000.0
_REF_PERM_TDS = 350.0
_REF_PERM_PRESSURE = 1.0
_REF_FEED_PRESSURE = 60.0
_REF_DP = 2.0


def _avg_feed_conc_tds(feed_tds: float, feed_flow: float, perm_flow: float, perm_tds: float) -> float:
    conc_flow = max(feed_flow - perm_flow, 1e-6)
    conc_tds = (feed_flow * feed_tds - perm_flow * perm_tds) / conc_flow
    return 0.5 * (feed_tds + conc_tds)


def _reference_ndp() -> float:
    avg_tds = _avg_feed_conc_tds(_REF_FEED_TDS, _REF_FEED_FLOW, _REF_PERM_FLOW, _REF_PERM_TDS)
    osm = osmotic_pressure_bar(avg_tds, _REF_TEMP_C) - osmotic_pressure_bar(_REF_PERM_TDS, _REF_TEMP_C)
    return (_REF_FEED_PRESSURE - 0.5 * _REF_DP) - _REF_PERM_PRESSURE - osm


def _make_record(
    *,
    index: int,
    is_ref: int,
    temp_c: float,
    feed_pressure: float,
    dp: float,
    feed_flow: float,
    perm_flow: float,
    feed_tds: float = _REF_FEED_TDS,
    perm_tds: float = _REF_PERM_TDS,
    sec: float = 3.2,
) -> dict[str, Any]:
    conc_pressure = feed_pressure - dp
    conc_flow = max(feed_flow - perm_flow, 0.0)
    recovery_pct = (perm_flow / feed_flow) * 100.0 if feed_flow > 0 else 0.0
    ts = (_BASE_TIME + timedelta(minutes=5 * index)).isoformat()
    return {
        "timestamp": ts,
        "normalization_units": UNITS,
        "normalization_reference": is_ref,
        "temperature": round(temp_c, 4),
        "feed_pressure": round(feed_pressure, 6),
        "concentrate_pressure": round(conc_pressure, 6),
        "permeate_pressure": _REF_PERM_PRESSURE,
        "differential_pressure": round(dp, 4),
        "feed_flow": round(feed_flow, 6),
        "permeate_flow": round(perm_flow, 6),
        "concentrate_flow": round(conc_flow, 6),
        "feed_tds": round(feed_tds, 2),
        "permeate_tds": round(perm_tds, 2),
        "recovery_pct": round(recovery_pct, 4),
        "specific_energy_consumption": round(sec, 4),
        "permeate_flow_m3_h": round(perm_flow, 6),
        "feed_flow_m3_h": round(feed_flow, 6),
        "feed_pressure_bar": round(feed_pressure, 6),
        "differential_pressure_bar": round(dp, 4),
        "permeate_tds_mg_l": round(perm_tds, 2),
    }


def simulate_telemetry_batch(
    scenario: str = "normal",
    steps: int = 12,
    start_index: int = 0,
) -> dict[str, Any]:
    """Generate a synthetic, read-only RO telemetry batch and run screening helpers."""
    normalized_scenario = str(scenario or "normal").strip().lower()
    if normalized_scenario not in SUPPORTED_SCENARIOS:
        raise ValueError(
            f"Unsupported scenario {scenario!r}. Choose one of: {', '.join(SUPPORTED_SCENARIOS)}."
        )

    safe_steps = max(4, min(int(steps), 120))
    safe_start = max(0, int(start_index))
    ref_count = min(3, max(1, safe_steps // 4))
    ref_ndp = _reference_ndp()

    records: list[dict[str, Any]] = []
    for offset in range(safe_steps):
        idx = safe_start + offset
        is_ref = 1 if offset < ref_count else 0

        if normalized_scenario == "normal":
            ripple = ((offset % 5) - 2) * 0.12
            records.append(
                _make_record(
                    index=idx,
                    is_ref=is_ref,
                    temp_c=_REF_TEMP_C + ripple * 0.25,
                    feed_pressure=_REF_FEED_PRESSURE + ripple * 0.2,
                    dp=_REF_DP + ripple * 0.03,
                    feed_flow=_REF_FEED_FLOW + ripple * 0.6,
                    perm_flow=_REF_PERM_FLOW + ripple * 0.27,
                    perm_tds=_REF_PERM_TDS + ripple * 3.0,
                    sec=3.20 + ripple * 0.02,
                )
            )
        elif normalized_scenario == "cooling_shift":
            if is_ref:
                records.append(
                    _make_record(
                        index=idx,
                        is_ref=1,
                        temp_c=_REF_TEMP_C,
                        feed_pressure=_REF_FEED_PRESSURE,
                        dp=_REF_DP,
                        feed_flow=_REF_FEED_FLOW,
                        perm_flow=_REF_PERM_FLOW,
                        sec=3.20,
                    )
                )
            else:
                temp_c = 20.0
                tcf = temperature_correction_factor(temp_c)
                avg_tds = _avg_feed_conc_tds(_REF_FEED_TDS, _REF_FEED_FLOW, _REF_PERM_FLOW, _REF_PERM_TDS)
                osm = osmotic_pressure_bar(avg_tds, temp_c) - osmotic_pressure_bar(_REF_PERM_TDS, temp_c)
                # Keep actual NDP equal to reference NDP so cooling alone drives raw flow down.
                feed_p = ref_ndp + _REF_PERM_PRESSURE + osm + 0.5 * _REF_DP
                raw_perm = _REF_PERM_FLOW * tcf
                raw_feed = raw_perm / (_REF_PERM_FLOW / _REF_FEED_FLOW)
                records.append(
                    _make_record(
                        index=idx,
                        is_ref=0,
                        temp_c=temp_c,
                        feed_pressure=feed_p,
                        dp=_REF_DP,
                        feed_flow=raw_feed,
                        perm_flow=raw_perm,
                        sec=3.28,
                    )
                )
        elif normalized_scenario == "fouling_drift":
            if is_ref:
                progress = 0.0
            else:
                denom = max(1, safe_steps - ref_count)
                progress = (offset - ref_count + 1) / denom
            dp = _REF_DP + 1.2 * progress
            perm_flow = _REF_PERM_FLOW * (1.0 - 0.16 * progress)
            feed_flow = _REF_FEED_FLOW * (1.0 - 0.10 * progress)
            feed_p = _REF_FEED_PRESSURE + 0.6 * progress
            sec = 3.20 + 0.45 * progress
            records.append(
                _make_record(
                    index=idx,
                    is_ref=is_ref,
                    temp_c=_REF_TEMP_C,
                    feed_pressure=feed_p,
                    dp=dp,
                    feed_flow=feed_flow,
                    perm_flow=perm_flow,
                    perm_tds=_REF_PERM_TDS + 40.0 * progress,
                    sec=sec,
                )
            )
        else:  # sensor_flatline
            ripple = ((offset % 4) - 1.5) * 0.1
            records.append(
                _make_record(
                    index=idx,
                    is_ref=is_ref,
                    temp_c=_REF_TEMP_C,
                    feed_pressure=_REF_FEED_PRESSURE + ripple * 0.3,
                    dp=_REF_DP + ripple * 0.05,
                    feed_flow=_REF_FEED_FLOW + ripple * 0.8,
                    perm_flow=_REF_PERM_FLOW,  # frozen transmitter reading
                    perm_tds=_REF_PERM_TDS + ripple * 4.0,
                    sec=3.20 + ripple * 0.03,
                )
            )

    normalization = normalize_ro_performance(records)
    sensor_health = screen_sensor_health(records)
    early_warning = analyze_early_warnings(records)
    roi_estimate = estimate_roi_from_normalization(normalization)

    return {
        "scenario": normalized_scenario,
        "mode": "read_only_simulation",
        "physical_action_authorized": False,
        "record_count": len(records),
        "records": records,
        "sensor_health": sensor_health,
        "normalization": normalization,
        "early_warning": early_warning,
        "roi_estimate": roi_estimate,
    }
