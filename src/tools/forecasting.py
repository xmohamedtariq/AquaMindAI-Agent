"""10-domain deterministic operational forecasting for RO desalination trains.

Read-only advisory model producing modeled/illustrative projections across
performance, reliability, energy, and financial domains (USD & AED).
"""

from __future__ import annotations

import math
from typing import Any

USD_TO_AED = 3.6725


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _extract_series(records: list[dict[str, Any]], aliases: tuple[str, ...]) -> list[float]:
    vals: list[float] = []
    for row in records:
        if not isinstance(row, dict):
            continue
        for key in aliases:
            if key in row and row[key] is not None:
                v = _to_float(row[key])
                if v is not None:
                    vals.append(v)
                    break
    return vals


def _linear_slope_per_step(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    x_mean = (n - 1) / 2.0
    y_mean = sum(values) / n
    denom = sum((i - x_mean) ** 2 for i in range(n))
    if denom <= 0:
        return 0.0
    return sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values)) / denom


def _risk_from_delta(delta_pct: float, *, bad_when_negative: bool = False) -> str:
    mag = -delta_pct if bad_when_negative else delta_pct
    if mag >= 10.0:
        return "high"
    if mag >= 4.0:
        return "medium"
    return "low"


def _make_domain(
    *,
    current_value: float,
    projected_value: float,
    unit: str,
    risk_level: str,
    method: str,
    trend_note: str,
    usd: float | None = None,
    fx_rate: float = USD_TO_AED,
) -> dict[str, Any]:
    delta_pct = ((projected_value - current_value) / abs(current_value) * 100.0) if current_value != 0 else 0.0
    item: dict[str, Any] = {
        "current_value": round(current_value, 3),
        "projected_value": round(projected_value, 3),
        "delta_pct": round(delta_pct, 2),
        "unit": unit,
        "risk_level": risk_level,
        "method": method,
        "trend_note": trend_note,
    }
    if usd is not None:
        item["usd"] = round(usd, 2)
        item["aed"] = round(usd * fx_rate, 2)
    return item


def forecast_plant_operations(
    records: list[dict[str, Any]] | None = None,
    horizon_days: int = 30,
    capacity_m3_day: float = 5000.0,
    fx_rate: float = USD_TO_AED,
) -> dict[str, Any]:
    """Forecast 10 RO operational domains over ``horizon_days``."""
    safe_horizon = max(1, min(int(horizon_days), 365))
    safe_capacity = max(1.0, float(capacity_m3_day))
    safe_fx = float(fx_rate) if _to_float(fx_rate) and float(fx_rate) > 0 else USD_TO_AED
    safe_records = records if isinstance(records, list) else []

    flow_s = _extract_series(safe_records, ("normalized_permeate_flow_m3_h", "normalized_flow_m3_h", "permeate_flow_m3_h", "permeate_flow"))
    dp_s = _extract_series(safe_records, ("differential_pressure_bar", "differential_pressure", "pressure_drop", "dp"))
    sec_s = _extract_series(safe_records, ("specific_energy_consumption", "sec", "energy_kwh_m3"))
    sp_s = _extract_series(safe_records, ("normalized_salt_passage_pct", "salt_passage_pct", "permeate_tds_mg_l"))
    rec_s = _extract_series(safe_records, ("recovery_pct", "recovery_rate_pct", "recovery"))

    used_fallback = len(safe_records) < 3 or (not flow_s and not dp_s and not sec_s)
    fallback_note = (
        "Synthetic baseline fallback used due to missing or short telemetry history."
        if used_fallback
        else "Linear drift extrapolation from provided RO telemetry records."
    )

    # Current & projected values
    curr_flow = flow_s[-1] if flow_s else (safe_capacity / 24.0)
    flow_slope = _linear_slope_per_step(flow_s) if len(flow_s) >= 2 else (-curr_flow * 0.0018)
    proj_flow = max(0.0, curr_flow + flow_slope * safe_horizon)

    curr_dp = dp_s[-1] if dp_s else 2.15
    dp_slope = _linear_slope_per_step(dp_s) if len(dp_s) >= 2 else 0.008
    proj_dp = max(0.2, curr_dp + dp_slope * safe_horizon)

    curr_sec = sec_s[-1] if sec_s else 3.20
    sec_slope = _linear_slope_per_step(sec_s) if len(sec_s) >= 2 else 0.0045
    proj_sec = max(1.0, curr_sec + sec_slope * safe_horizon)

    curr_sp = sp_s[-1] if sp_s else 1.15
    if curr_sp > 25.0:
        # Convert permeate TDS-like scale to illustrative % salt passage
        curr_sp = round(curr_sp / 350.0, 3)
        sp_slope = 0.004
    else:
        sp_slope = _linear_slope_per_step(sp_s) if len(sp_s) >= 2 else 0.005
    proj_sp = max(0.05, curr_sp + sp_slope * safe_horizon)

    # Days to CIP threshold (e.g., +15% dP or -10% normalized flow)
    dp_threshold = (dp_s[0] if dp_s else 2.0) * 1.15
    dp_headroom = max(0.0, dp_threshold - curr_dp)
    if dp_slope > 1e-6:
        curr_days_cip = min(180.0, dp_headroom / dp_slope)
    else:
        curr_days_cip = 90.0
    proj_days_cip = max(0.0, curr_days_cip - safe_horizon * 0.65)
    cip_risk = "high" if proj_days_cip <= 14 else ("medium" if proj_days_cip <= 35 else "low")

    # Remaining membrane life (months)
    curr_life_mo = 38.0
    wear_accel = 1.0 + max(0.0, (proj_dp - curr_dp) / max(curr_dp, 0.1)) * 2.0
    proj_life_mo = max(1.0, curr_life_mo - (safe_horizon / 30.0) * wear_accel)
    life_risk = "high" if wear_accel >= 1.3 else ("medium" if wear_accel >= 1.12 else "low")

    # Financial projections over horizon (USD & AED)
    horizon_m3 = safe_capacity * safe_horizon
    elec_rate_usd = 0.08
    curr_chem_usd = horizon_m3 * 0.028
    proj_chem_usd = curr_chem_usd * (1.0 + (0.08 if proj_dp > curr_dp else 0.02))

    excess_sec = max(0.0, proj_sec - curr_sec)
    curr_energy_overrun_usd = max(0.0, (curr_sec - 3.0) * horizon_m3 * elec_rate_usd)
    proj_energy_overrun_usd = max(0.0, (proj_sec - 3.0 + excess_sec * 0.2) * horizon_m3 * elec_rate_usd)

    curr_downtime_usd = 2.0 * 800.0
    proj_downtime_usd = (8.0 if cip_risk == "high" else (4.0 if cip_risk == "medium" else 2.0)) * 800.0

    curr_rec = rec_s[-1] if rec_s else 45.0
    rec_slope = _linear_slope_per_step(rec_s) if len(rec_s) >= 2 else -0.02
    proj_rec = max(20.0, min(85.0, curr_rec + rec_slope * safe_horizon))

    method_name = "synthetic_baseline_projection_v1" if used_fallback else "linear_trend_extrapolation_v1"

    domains: dict[str, dict[str, Any]] = {
        "normalized_permeate_flow": _make_domain(
            current_value=curr_flow,
            projected_value=proj_flow,
            unit="m³/h",
            risk_level=_risk_from_delta((proj_flow - curr_flow) / max(curr_flow, 1e-6) * 100.0, bad_when_negative=True),
            method=method_name,
            trend_note="Tracks fouling/compaction decline relative to reference baseline.",
        ),
        "differential_pressure_bar": _make_domain(
            current_value=curr_dp,
            projected_value=proj_dp,
            unit="bar",
            risk_level=_risk_from_delta((proj_dp - curr_dp) / max(curr_dp, 1e-6) * 100.0),
            method=method_name,
            trend_note="Rising ΔP indicates spacer restriction or bio/colloidal fouling.",
        ),
        "specific_energy_consumption_kwh_m3": _make_domain(
            current_value=curr_sec,
            projected_value=proj_sec,
            unit="kWh/m³",
            risk_level=_risk_from_delta((proj_sec - curr_sec) / max(curr_sec, 1e-6) * 100.0),
            method=method_name,
            trend_note="Higher SEC reflects increased feed pressure required to sustain output.",
        ),
        "salt_passage_pct": _make_domain(
            current_value=curr_sp,
            projected_value=proj_sp,
            unit="%",
            risk_level=_risk_from_delta((proj_sp - curr_sp) / max(curr_sp, 1e-6) * 100.0),
            method=method_name,
            trend_note="Monitors membrane rejection integrity and scaling concentration polarization.",
        ),
        "days_to_cip_threshold": _make_domain(
            current_value=curr_days_cip,
            projected_value=proj_days_cip,
            unit="days",
            risk_level=cip_risk,
            method="threshold_headroom_v1",
            trend_note="Estimated days remaining before +15% ΔP cleaning review gate.",
        ),
        "membrane_remaining_life_months": _make_domain(
            current_value=curr_life_mo,
            projected_value=proj_life_mo,
            unit="months",
            risk_level=life_risk,
            method="accelerated_wear_heuristic_v1",
            trend_note="Illustrative remaining useful life adjusted for ΔP stress.",
        ),
        "chemical_dosing_cost": _make_domain(
            current_value=curr_chem_usd,
            projected_value=proj_chem_usd,
            unit="USD/horizon",
            risk_level="medium" if proj_chem_usd > curr_chem_usd * 1.05 else "low",
            method="opex_rate_projection_v1",
            trend_note="Projected antiscalant/pretreatment chemical cost over horizon.",
            usd=proj_chem_usd,
            fx_rate=safe_fx,
        ),
        "energy_cost_overrun": _make_domain(
            current_value=curr_energy_overrun_usd,
            projected_value=proj_energy_overrun_usd,
            unit="USD/horizon",
            risk_level="high" if proj_energy_overrun_usd > curr_energy_overrun_usd * 1.25 else ("medium" if proj_energy_overrun_usd > curr_energy_overrun_usd * 1.05 else "low"),
            method="sec_tariff_projection_v1",
            trend_note="Estimated electricity cost penalty above 3.0 kWh/m³ reference.",
            usd=proj_energy_overrun_usd,
            fx_rate=safe_fx,
        ),
        "downtime_risk_exposure": _make_domain(
            current_value=curr_downtime_usd,
            projected_value=proj_downtime_usd,
            unit="USD/horizon",
            risk_level=cip_risk,
            method="risk_weighted_exposure_v1",
            trend_note="Illustrative forced-outage cost exposure linked to fouling headroom.",
            usd=proj_downtime_usd,
            fx_rate=safe_fx,
        ),
        "recovery_ratio_and_brine": _make_domain(
            current_value=curr_rec,
            projected_value=proj_rec,
            unit="%",
            risk_level="medium" if proj_rec < curr_rec - 1.5 else "low",
            method=method_name,
            trend_note="Tracks permeate recovery vs. brine reject fraction.",
        ),
    }

    return {
        "horizon_days": safe_horizon,
        "capacity_m3_day": safe_capacity,
        "fx_rate_usd_to_aed": safe_fx,
        "used_synthetic_fallback": used_fallback,
        "fallback_disclosure": fallback_note,
        "domains": domains,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "modeled_illustrative",
    }
