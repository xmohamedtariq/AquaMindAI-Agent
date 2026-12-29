"""Human-in-the-loop CMMS Work Order draft and 7-pillar RO operational loss / ROI estimator."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

USD_TO_AED = 3.6725


def estimate_business_roi(
    *,
    plant_capacity_m3_day: float = 5000.0,
    annual_operating_days: int = 330,
    excess_sec_kwh_per_m3: float = 0.08,
    electricity_rate_usd_per_kwh: float = 0.08,
    avoided_wrong_cip_cycles_per_year: int = 2,
    cost_per_cip_usd: float = 4500.0,
    cip_waste_disposal_usd_per_cycle: float = 950.0,
    avoided_downtime_hours_per_year: float = 12.0,
    downtime_cost_per_hour_usd: float = 800.0,
    membrane_element_count: int = 240,
    cost_per_membrane_element_usd: float = 1500.0,
    baseline_membrane_life_years: float = 5.0,
    extended_membrane_life_months: float = 6.0,
    saved_engineering_hours_per_year: float = 120.0,
    engineering_hourly_rate_usd: float = 45.0,
    excess_chemical_cost_usd_per_m3: float = 0.005,
    agent_annual_cost_usd: float = 12_000.0,
) -> dict[str, Any]:
    """Estimate transparent annual operational loss reduction across all 7 RO OPEX loss pillars."""
    annual_production_m3 = max(0.0, plant_capacity_m3_day) * max(0, annual_operating_days)

    avoided_energy_penalty_usd = max(0.0, excess_sec_kwh_per_m3) * annual_production_m3 * max(0.0, electricity_rate_usd_per_kwh)
    avoided_wrong_cip_usd = max(0, avoided_wrong_cip_cycles_per_year) * max(0.0, cost_per_cip_usd)
    avoided_cip_waste_disposal_usd = max(0, avoided_wrong_cip_cycles_per_year) * max(0.0, cip_waste_disposal_usd_per_cycle)
    avoided_downtime_usd = max(0.0, avoided_downtime_hours_per_year) * max(0.0, downtime_cost_per_hour_usd)

    total_membrane_set_usd = max(0, membrane_element_count) * max(0.0, cost_per_membrane_element_usd)
    base_years = max(0.5, baseline_membrane_life_years)
    new_years = base_years + (max(0.0, extended_membrane_life_months) / 12.0)
    deferred_membrane_replacement_usd = (total_membrane_set_usd / base_years) - (total_membrane_set_usd / new_years)

    saved_engineering_hours_usd = max(0.0, saved_engineering_hours_per_year) * max(0.0, engineering_hourly_rate_usd)
    avoided_chemical_overdosing_usd = max(0.0, excess_chemical_cost_usd_per_m3) * annual_production_m3

    pillars = {
        "avoided_energy_penalty_usd": round(avoided_energy_penalty_usd, 2),
        "avoided_wrong_cip_usd": round(avoided_wrong_cip_usd, 2),
        "avoided_cip_waste_disposal_usd": round(avoided_cip_waste_disposal_usd, 2),
        "avoided_downtime_usd": round(avoided_downtime_usd, 2),
        "deferred_membrane_replacement_usd": round(deferred_membrane_replacement_usd, 2),
        "saved_engineering_hours_usd": round(saved_engineering_hours_usd, 2),
        "avoided_chemical_overdosing_usd": round(avoided_chemical_overdosing_usd, 2),
    }
    gross_savings_usd = sum(pillars.values())
    net_savings_usd = gross_savings_usd - max(0.0, agent_annual_cost_usd)

    return {
        "model": "ro_7_pillar_loss_reduction_v1",
        "assumptions": {
            "plant_capacity_m3_day": plant_capacity_m3_day,
            "annual_operating_days": annual_operating_days,
            "annual_production_m3": round(annual_production_m3, 2),
            "excess_sec_kwh_per_m3": excess_sec_kwh_per_m3,
            "electricity_rate_usd_per_kwh": electricity_rate_usd_per_kwh,
            "avoided_wrong_cip_cycles_per_year": avoided_wrong_cip_cycles_per_year,
            "cost_per_cip_usd": cost_per_cip_usd,
            "cip_waste_disposal_usd_per_cycle": cip_waste_disposal_usd_per_cycle,
            "avoided_downtime_hours_per_year": avoided_downtime_hours_per_year,
            "downtime_cost_per_hour_usd": downtime_cost_per_hour_usd,
            "membrane_element_count": membrane_element_count,
            "cost_per_membrane_element_usd": cost_per_membrane_element_usd,
            "baseline_membrane_life_years": baseline_membrane_life_years,
            "extended_membrane_life_months": extended_membrane_life_months,
            "saved_engineering_hours_per_year": saved_engineering_hours_per_year,
            "engineering_hourly_rate_usd": engineering_hourly_rate_usd,
            "excess_chemical_cost_usd_per_m3": excess_chemical_cost_usd_per_m3,
            "agent_annual_cost_usd": agent_annual_cost_usd,
            "usd_to_aed_rate": USD_TO_AED,
            "note": (
                "Illustrative engineering estimate grounded in published RO OPEX ranges. "
                "Validate against plant-specific electricity tariffs, membrane quotes, chemical logs, and downtime history."
            ),
        },
        "breakdown_usd": pillars,
        "breakdown_aed": {k.replace("_usd", "_aed"): round(v * USD_TO_AED, 2) for k, v in pillars.items()},
        "annual_savings_usd": round(gross_savings_usd, 2),
        "annual_savings_aed": round(gross_savings_usd * USD_TO_AED, 2),
        "net_savings_usd": round(net_savings_usd, 2),
        "net_savings_aed": round(net_savings_usd * USD_TO_AED, 2),
        "savings_per_m3_usd": round(gross_savings_usd / annual_production_m3, 4) if annual_production_m3 > 0 else 0.0,
    }


def estimate_roi_from_normalization(
    normalization: dict[str, Any] | None,
    *,
    plant_capacity_m3_day: float = 5000.0,
) -> dict[str, Any]:
    """Attach normalization-driven operational risk signals to the 7-pillar ROI estimate."""
    base = estimate_business_roi(plant_capacity_m3_day=plant_capacity_m3_day)

    deltas: dict[str, Any] = {}
    if isinstance(normalization, dict) and isinstance(normalization.get("delta_pct"), dict):
        deltas = normalization["delta_pct"]

    raw_delta = deltas.get("permeate_flow_m3_h")
    norm_delta = deltas.get("normalized_permeate_flow_m3_h")

    raw_val = float(raw_delta) if isinstance(raw_delta, (int, float)) and not isinstance(raw_delta, bool) else None
    norm_val = float(norm_delta) if isinstance(norm_delta, (int, float)) and not isinstance(norm_delta, bool) else None

    wrong_cip_risk_detected = bool(
        raw_val is not None
        and norm_val is not None
        and raw_val <= -5.0
        and abs(norm_val) <= 3.0
    )
    real_decline_detected = bool(norm_val is not None and norm_val <= -5.0)

    if wrong_cip_risk_detected:
        signal = "wrong_cip_risk_detected"
        signal_message = (
            "Raw permeate flow declined >= 5% while normalized flow stayed within ±3%. "
            "Verify operating conditions before scheduling CIP to avoid unnecessary cleaning cost."
        )
    elif real_decline_detected:
        signal = "real_decline_detected"
        signal_message = (
            "Normalized permeate flow declined >= 5%. "
            "Perform engineering and sensor-health verification to isolate true fouling or scaling."
        )
    elif raw_val is None or norm_val is None:
        signal = "unavailable"
        signal_message = (
            "Normalization deltas unavailable; base 7-pillar ROI figures remain illustrative only."
        )
    else:
        signal = "stable_or_inconclusive"
        signal_message = (
            "No strong wrong-CIP or normalized-decline trigger detected in the current window."
        )

    return {
        **base,
        "wrong_cip_risk_detected": wrong_cip_risk_detected,
        "real_decline_detected": real_decline_detected,
        "signal": signal,
        "signal_message": signal_message,
        "note": (
            "Illustrative engineering estimates based on the ro_7_pillar_loss_reduction_v1 model "
            "until validated against real plant electricity tariffs, chemical costs, membrane quotes, "
            "and historical downtime records."
        ),
        "physical_action_authorized": False,
    }


def draft_cmms_work_order(
    *,
    asset_id: str,
    hypothesis_label: str,
    severity: str,
    verification_steps: list[str],
    recommended_cip_family: str = "verify_before_cip",
    owner_role: str = "RO Process Engineer",
    roi_estimate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Create a draft CMMS maintenance work order requiring human approval.

    Never dispatches physical commands or commits externally without sign-off.
    """
    work_order_id = f"WO-{uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    checklist = [
        {"step": idx, "action": step, "completed": False}
        for idx, step in enumerate(verification_steps, start=1)
    ]

    return {
        "work_order_id": work_order_id,
        "created_at_utc": created_at,
        "status": "DRAFT_PENDING_APPROVAL",
        "permission_level": "ASK_ON_WRITE",
        "requires_human_approval": True,
        "asset_id": asset_id,
        "priority": severity.upper(),
        "title": f"Investigate: {hypothesis_label} ({asset_id})",
        "owner_role": owner_role,
        "recommended_cip_family": recommended_cip_family,
        "verification_checklist": checklist,
        "roi_estimate": roi_estimate if roi_estimate is not None else estimate_business_roi(),
        "escalation_email_draft": {
            "subject": f"[ACTION REQUIRED - {severity.upper()}] {asset_id}: {hypothesis_label}",
            "body": (
                f"AquaMindAI-Agent drafted work order {work_order_id} for {asset_id}. "
                f"Likely cause hypothesis: {hypothesis_label}. "
                f"Recommended check before CIP: {recommended_cip_family}. "
                "Human review and sign-off are required before any field or CIP action."
            ),
        },
    }
