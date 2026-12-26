"""Virtual soft sensors for RO desalination monitoring.

Every channel is explicitly tagged as a virtual estimate requiring physical
instrument verification prior to operational decisions.
"""

from __future__ import annotations

import math
from typing import Any


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _pick(data: dict[str, Any], aliases: tuple[str, ...], default: float) -> float:
    for key in aliases:
        if key in data and data[key] is not None:
            val = _to_float(data[key])
            if val is not None:
                return val
    return default


def _channel(
    value: float,
    unit: str,
    rel_spread: float,
    confidence_pct: int,
    method: str,
) -> dict[str, Any]:
    low = value * (1.0 - rel_spread)
    high = value * (1.0 + rel_spread)
    return {
        "value": round(value, 3),
        "unit": unit,
        "confidence_band": {
            "low": round(min(low, high), 3),
            "high": round(max(low, high), 3),
            "confidence_pct": confidence_pct,
        },
        "estimation_method": method,
        "is_virtual": True,
        "requires_physical_verification": True,
    }


def estimate_soft_sensors(
    record: dict[str, Any],
    baseline: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate 4 virtual RO channels from a single operating record."""
    rec = record if isinstance(record, dict) else {}
    base = baseline if isinstance(baseline, dict) else {}

    perm_flow = _pick(rec, ("permeate_flow_m3_h", "permeate_flow", "product_flow"), 200.0)
    feed_p = _pick(rec, ("feed_pressure_bar", "feed_pressure"), 55.0)
    conc_p = _pick(rec, ("concentrate_pressure_bar", "concentrate_pressure"), max(1.0, feed_p - 2.1))
    temp_c = _pick(rec, ("temperature_c", "temperature"), 25.0)
    dp_obs = _pick(rec, ("differential_pressure_bar", "differential_pressure", "pressure_drop"), max(0.5, feed_p - conc_p))

    base_flow = _pick(base, ("permeate_flow_m3_h", "permeate_flow", "product_flow"), perm_flow)
    base_dp = _pick(base, ("differential_pressure_bar", "differential_pressure", "pressure_drop"), 2.0)
    base_p = _pick(base, ("feed_pressure_bar", "feed_pressure"), 55.0)

    # Temperature correction factor approximation
    coeff = 2640.0 if temp_c >= 25.0 else 3020.0
    tcf = math.exp(coeff * (1.0 / 298.0 - 1.0 / (273.0 + max(1.0, min(45.0, temp_c)))))
    p_ratio = base_p / max(feed_p, 1.0)
    virt_norm_flow = max(0.0, perm_flow * (1.0 / max(tcf, 0.2)) * p_ratio)

    virt_dp = max(0.1, dp_obs)
    dp_ratio = virt_dp / max(base_dp, 0.1)
    flow_loss_ratio = max(0.0, (base_flow - virt_norm_flow) / max(base_flow, 1.0))
    fouling_index = max(0.0, min(100.0, (dp_ratio - 1.0) * 120.0 + flow_loss_ratio * 150.0))

    # Simplified hydraulic SEC estimate (kWh/m3) with pump/ERD heuristic
    virt_sec = max(1.2, 2.1 + (feed_p / 55.0) * 1.1)

    channels = {
        "virtual_normalized_flow": _channel(
            virt_norm_flow,
            "m³/h",
            0.05,
            82,
            "astm_d4516_tcf_ndp_proxy_v1",
        ),
        "virtual_differential_pressure_bar": _channel(
            virt_dp,
            "bar",
            0.08,
            78,
            "feed_concentrate_pressure_balance_v1",
        ),
        "virtual_fouling_index": _channel(
            fouling_index,
            "index (0–100)",
            0.12,
            72,
            "composite_dp_flow_drift_v1",
        ),
        "virtual_sec_kwh_m3": _channel(
            virt_sec,
            "kWh/m³",
            0.07,
            80,
            "hydraulic_pressure_sec_proxy_v1",
        ),
    }

    return {
        "channels": channels,
        "warning": "VIRTUAL ESTIMATE — Requires Physical Verification before operational action.",
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "modeled_illustrative",
    }
