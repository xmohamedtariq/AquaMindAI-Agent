"""Marine intake risk screening guard (read-only advisory).

Screens HAB / red-tide / algal bloom indicators, oil-sheen / hydrocarbon
detection, and shutdown biofouling stagnation risk.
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


_RISK_RANK = {"low": 0, "moderate": 1, "high": 2, "critical": 3}


def _bump_risk(current: str, candidate: str) -> str:
    return candidate if _RISK_RANK.get(candidate, 0) > _RISK_RANK.get(current, 0) else current


def assess_marine_intake_risk(
    turbidity_ntu: float | None = None,
    chlorophyll_ug_l: float | None = None,
    oil_sheen_detected: bool = False,
    temp_c: float = 30.0,
    shutdown_hours: float = 0.0,
    dissolved_oxygen_mg_l: float | None = None,
) -> dict[str, Any]:
    """Assess raw seawater intake risk factors in strictly read-only mode."""
    overall = "low"
    alerts: list[dict[str, str]] = []
    checks: list[str] = []

    turb = _to_float(turbidity_ntu)
    chl = _to_float(chlorophyll_ug_l)
    temp = _to_float(temp_c)
    shutdown = max(0.0, _to_float(shutdown_hours) or 0.0)
    do_val = _to_float(dissolved_oxygen_mg_l)

    if bool(oil_sheen_detected):
        overall = _bump_risk(overall, "critical")
        alerts.append(
            {
                "code": "oil_sheen_hydrocarbon_spike",
                "severity": "critical",
                "message": "Surface oil sheen / hydrocarbon indicator detected at intake.",
            }
        )
        checks.append("Inspect intake booms, skimmers, and hydrocarbon analyzers immediately.")

    if chl is not None and chl >= 10.0:
        overall = _bump_risk(overall, "high")
        alerts.append(
            {
                "code": "hab_red_tide_algal_bloom",
                "severity": "high",
                "message": f"Elevated chlorophyll-a ({chl:.1f} µg/L) indicates potential HAB / red-tide bloom.",
            }
        )
        checks.append("Confirm algal cell counts and DAF/UF pretreatment loading with lab personnel.")
    elif chl is not None and chl >= 5.0:
        overall = _bump_risk(overall, "moderate")
        alerts.append(
            {
                "code": "algal_activity_watch",
                "severity": "moderate",
                "message": f"Moderate chlorophyll-a elevation ({chl:.1f} µg/L) warrants increased monitoring.",
            }
        )
        checks.append("Increase intake SDI and chlorophyll sampling frequency.")

    if turb is not None and turb >= 15.0:
        overall = _bump_risk(overall, "high")
        alerts.append(
            {
                "code": "high_intake_turbidity",
                "severity": "high",
                "message": f"High intake turbidity ({turb:.1f} NTU) risks rapid cartridge and UF fouling.",
            }
        )
        checks.append("Verify pretreatment coagulant feed status and filter backwash differential pressure.")
    elif turb is not None and turb >= 5.0:
        overall = _bump_risk(overall, "moderate")
        alerts.append(
            {
                "code": "elevated_intake_turbidity",
                "severity": "moderate",
                "message": f"Moderately elevated intake turbidity ({turb:.1f} NTU).",
            }
        )
        checks.append("Track cartridge filter ΔP trend across the next shift.")

    if shutdown >= 24.0:
        overall = _bump_risk(overall, "high")
        alerts.append(
            {
                "code": "shutdown_biofouling_stagnation",
                "severity": "high",
                "message": f"Extended shutdown ({shutdown:.1f} h) increases warm-seawater biofouling stagnation risk.",
            }
        )
        checks.append("Confirm approved permeate flush / preservation status with operations supervisor.")
    elif shutdown >= 8.0 and (temp is None or temp >= 25.0):
        overall = _bump_risk(overall, "moderate")
        alerts.append(
            {
                "code": "stagnation_watch",
                "severity": "moderate",
                "message": f"Train offline {shutdown:.1f} h at {temp if temp is not None else 25.0:.1f} °C.",
            }
        )
        checks.append("Review stagnant-train flushing SOP prior to restart.")

    if do_val is not None and do_val < 3.0:
        overall = _bump_risk(overall, "moderate")
        alerts.append(
            {
                "code": "low_dissolved_oxygen",
                "severity": "moderate",
                "message": f"Low dissolved oxygen ({do_val:.1f} mg/L) may correlate with organic/algal decay.",
            }
        )
        checks.append("Cross-check intake DO probe calibration and ORP/biocide monitoring records.")

    if not checks:
        checks.append("Continue routine intake turbidity, chlorophyll, and SDI monitoring.")

    return {
        "overall_risk": overall,
        "inputs": {
            "turbidity_ntu": turb,
            "chlorophyll_ug_l": chl,
            "oil_sheen_detected": bool(oil_sheen_detected),
            "temp_c": temp,
            "shutdown_hours": shutdown,
            "dissolved_oxygen_mg_l": do_val,
        },
        "alerts": alerts,
        "recommended_human_checks": checks,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }
