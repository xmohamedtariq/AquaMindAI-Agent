"""Transparent Gross vs. Net ROI Engine with 3 illustrative realization scenarios."""

from __future__ import annotations

from typing import Any

from src.tools.work_order import USD_TO_AED, estimate_business_roi


def _scenario_entry(
    *,
    name: str,
    label: str,
    realization_factor: float,
    base_gross_usd: float,
    total_cost_usd: float,
    fx_rate: float,
) -> dict[str, Any]:
    gross_usd = max(0.0, base_gross_usd * realization_factor)
    net_usd = gross_usd - total_cost_usd
    payback_months = (
        round((total_cost_usd / gross_usd) * 12.0, 1)
        if gross_usd > 0 and net_usd > 0
        else None
    )
    return {
        "scenario": name,
        "label": label,
        "realization_pct": int(round(realization_factor * 100)),
        "gross_annual_savings_usd": round(gross_usd, 2),
        "gross_annual_savings_aed": round(gross_usd * fx_rate, 2),
        "total_annual_cost_usd": round(total_cost_usd, 2),
        "total_annual_cost_aed": round(total_cost_usd * fx_rate, 2),
        "net_annual_savings_usd": round(net_usd, 2),
        "net_annual_savings_aed": round(net_usd * fx_rate, 2),
        "payback_months": payback_months,
        "classification": "ILLUSTRATIVE_ESTIMATE",
    }


def compute_roi_scenarios(
    *,
    gross_savings_usd: float | None = None,
    subscription_usd: float = 12_000.0,
    setup_usd: float = 0.0,
    hosting_usd: float = 1_200.0,
    currency: str = "USD",
    fx_rate: float = USD_TO_AED,
) -> dict[str, Any]:
    """Compute transparent Gross vs. Net ROI across conservative/base/optimistic scenarios."""
    if gross_savings_usd is None:
        base_gross = float(estimate_business_roi()["annual_savings_usd"])
    else:
        base_gross = max(0.0, float(gross_savings_usd))

    safe_sub = max(0.0, float(subscription_usd))
    safe_setup = max(0.0, float(setup_usd))
    safe_host = max(0.0, float(hosting_usd))
    safe_fx = float(fx_rate) if float(fx_rate) > 0 else USD_TO_AED
    safe_curr = str(currency or "USD").strip().upper()
    if safe_curr not in {"USD", "AED"}:
        safe_curr = "USD"

    total_cost_usd = safe_sub + safe_setup + safe_host
    net_usd = base_gross - total_cost_usd
    payback_months = (
        round((total_cost_usd / base_gross) * 12.0, 1)
        if base_gross > 0 and net_usd > 0
        else None
    )

    scenarios = {
        "conservative": _scenario_entry(
            name="conservative",
            label="Conservative (50% realized)",
            realization_factor=0.50,
            base_gross_usd=base_gross,
            total_cost_usd=total_cost_usd,
            fx_rate=safe_fx,
        ),
        "base": _scenario_entry(
            name="base",
            label="Base Case (75% realized)",
            realization_factor=0.75,
            base_gross_usd=base_gross,
            total_cost_usd=total_cost_usd,
            fx_rate=safe_fx,
        ),
        "optimistic": _scenario_entry(
            name="optimistic",
            label="Optimistic (100% realized)",
            realization_factor=1.00,
            base_gross_usd=base_gross,
            total_cost_usd=total_cost_usd,
            fx_rate=safe_fx,
        ),
    }

    return {
        "currency": safe_curr,
        "fx_rate_usd_to_aed": safe_fx,
        "gross_annual_savings_usd": round(base_gross, 2),
        "solution_costs_usd": {
            "subscription_annual_usd": round(safe_sub, 2),
            "implementation_setup_usd": round(safe_setup, 2),
            "hosting_support_est_usd": round(safe_host, 2),
            "total_annual_cost_usd": round(total_cost_usd, 2),
        },
        "net_annual_savings_usd": round(net_usd, 2),
        "payback_months": payback_months,
        "currency_aed": {
            "gross_annual_savings_aed": round(base_gross * safe_fx, 2),
            "subscription_annual_aed": round(safe_sub * safe_fx, 2),
            "implementation_setup_aed": round(safe_setup * safe_fx, 2),
            "hosting_support_est_aed": round(safe_host * safe_fx, 2),
            "total_annual_cost_aed": round(total_cost_usd * safe_fx, 2),
            "net_annual_savings_aed": round(net_usd * safe_fx, 2),
        },
        "scenarios": scenarios,
        "note": (
            "ILLUSTRATIVE_ESTIMATE: Gross savings derive from the 7-pillar RO operational loss model. "
            "Net ROI subtracts illustrative commercial subscription, setup, and hosting assumptions. "
            "Validate against plant-specific quotes before procurement decisions."
        ),
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "modeled_illustrative",
    }
