"""Human-in-the-loop CMMS Work Order draft and ROI estimator."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

USD_TO_AED = 3.6725


def estimate_business_roi(
    *,
    plant_capacity_m3_day: float = 5000.0,
    avoided_wrong_cip_cycles_per_year: int = 2,
    cost_per_cip_usd: float = 4500.0,
    avoided_downtime_hours_per_year: float = 12.0,
    downtime_cost_per_hour_usd: float = 800.0,
    agent_annual_cost_usd: float = 60.0,
) -> dict[str, Any]:
    """Estimate transparent annual ROI for an RO desalination facility."""
    cip_savings_usd = avoided_wrong_cip_cycles_per_year * cost_per_cip_usd
    downtime_savings_usd = avoided_downtime_hours_per_year * downtime_cost_per_hour_usd
    gross_savings_usd = cip_savings_usd + downtime_savings_usd
    net_savings_usd = gross_savings_usd - agent_annual_cost_usd

    return {
        "assumptions": {
            "plant_capacity_m3_day": plant_capacity_m3_day,
            "avoided_wrong_cip_cycles_per_year": avoided_wrong_cip_cycles_per_year,
            "cost_per_cip_usd": cost_per_cip_usd,
            "avoided_downtime_hours_per_year": avoided_downtime_hours_per_year,
            "downtime_cost_per_hour_usd": downtime_cost_per_hour_usd,
            "usd_to_aed_rate": USD_TO_AED,
            "note": "Illustrative engineering estimate; validate against plant-specific tariffs and CIP logs.",
        },
        "annual_savings_usd": round(gross_savings_usd, 2),
        "annual_savings_aed": round(gross_savings_usd * USD_TO_AED, 2),
        "net_savings_usd": round(net_savings_usd, 2),
        "net_savings_aed": round(net_savings_usd * USD_TO_AED, 2),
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
