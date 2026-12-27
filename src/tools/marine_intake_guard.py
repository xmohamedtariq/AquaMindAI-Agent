"""Marine intake risk screening guard & cross-stage root cause chain (read-only advisory).

Screens HAB / red-tide / algal bloom indicators, oil-sheen / hydrocarbon
detection, shutdown biofouling stagnation risk, and optional cross-stage
signals (DMF / SDI / cartridge ΔP / RO membrane response).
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


def _to_int(value: Any) -> int | None:
    num = _to_float(value)
    if num is None:
        return None
    return int(round(num))


_RISK_RANK = {"low": 0, "moderate": 1, "high": 2, "critical": 3}
_STAGE_RANK = {"NOT_PROVIDED": -1, "OK": 0, "WATCH": 1, "ELEVATED": 2, "CRITICAL": 3}


def _bump_risk(current: str, candidate: str) -> str:
    return candidate if _RISK_RANK.get(candidate, 0) > _RISK_RANK.get(current, 0) else current


def _bump_stage(current: str, candidate: str) -> str:
    return candidate if _STAGE_RANK.get(candidate, -1) > _STAGE_RANK.get(current, -1) else current


def build_cross_stage_root_cause(
    *,
    turbidity_ntu: float | None = None,
    chlorophyll_ug_l: float | None = None,
    oil_sheen_detected: bool = False,
    dissolved_oxygen_mg_l: float | None = None,
    sdi_15: float | None = None,
    sdi_5: float | None = None,
    dmf_service_hours: float | None = None,
    dmf_backwash_count: int | None = None,
    cartridge_dp_bar: float | None = None,
    normalized_flow_delta_pct: float | None = None,
    wrong_cip_risk_detected: bool | None = None,
) -> dict[str, Any]:
    """Build a deterministic 4-stage Intake -> DMF/SDI -> Cartridge -> RO Membrane causal chain."""
    turb = _to_float(turbidity_ntu)
    chl = _to_float(chlorophyll_ug_l)
    do_val = _to_float(dissolved_oxygen_mg_l)
    sdi15_v = _to_float(sdi_15)
    sdi5_v = _to_float(sdi_5)
    dmf_hrs = _to_float(dmf_service_hours)
    dmf_bw = _to_int(dmf_backwash_count)
    cart_dp = _to_float(cartridge_dp_bar)
    flow_d = _to_float(normalized_flow_delta_pct)
    oil = bool(oil_sheen_detected)

    # Stage 1: Intake
    intake_obs: dict[str, Any] = {}
    intake_checks: list[str] = []
    intake_status = "NOT_PROVIDED"
    if any(x is not None for x in (turb, chl, do_val)) or oil:
        intake_status = "OK"
    if oil:
        intake_obs["oil_sheen_detected"] = True
        intake_status = _bump_stage(intake_status, "CRITICAL")
        intake_checks.append("Inspect intake booms, skimmers, and hydrocarbon analyzers.")
    if turb is not None:
        intake_obs["turbidity_ntu"] = turb
        if turb >= 15.0:
            intake_status = _bump_stage(intake_status, "ELEVATED")
            intake_checks.append("Verify raw seawater turbidity spike and intake screening.")
        elif turb >= 5.0:
            intake_status = _bump_stage(intake_status, "WATCH")
            intake_checks.append("Monitor turbidity trend across the next shift.")
    if chl is not None:
        intake_obs["chlorophyll_ug_l"] = chl
        if chl >= 10.0:
            intake_status = _bump_stage(intake_status, "ELEVATED")
            intake_checks.append("Confirm algal bloom / HAB cell counts with laboratory.")
        elif chl >= 5.0:
            intake_status = _bump_stage(intake_status, "WATCH")
            intake_checks.append("Increase chlorophyll-a and intake sampling frequency.")
    if do_val is not None:
        intake_obs["dissolved_oxygen_mg_l"] = do_val
        if do_val < 3.0:
            intake_status = _bump_stage(intake_status, "WATCH")
            intake_checks.append("Cross-check DO probe calibration and organic decay indicators.")
    if not intake_checks:
        intake_checks.append(
            "Provide intake turbidity/chlorophyll/DO readings to confirm upstream load."
            if intake_status == "NOT_PROVIDED"
            else "Continue routine marine intake monitoring."
        )

    # Stage 2: Pretreatment (DMF / SDI)
    dmf_obs: dict[str, Any] = {}
    dmf_checks: list[str] = []
    dmf_status = "NOT_PROVIDED"
    if any(x is not None for x in (sdi15_v, sdi5_v, dmf_hrs, dmf_bw)):
        dmf_status = "OK"
    if sdi15_v is not None:
        dmf_obs["sdi_15"] = sdi15_v
        if sdi15_v >= 5.0:
            dmf_status = _bump_stage(dmf_status, "CRITICAL")
            dmf_checks.append("SDI15 >= 5.0 indicates severe particulate fouling potential.")
        elif sdi15_v >= 3.5:
            dmf_status = _bump_stage(dmf_status, "ELEVATED")
            dmf_checks.append("Inspect DMF media breakthrough and coagulant dosing.")
        elif sdi15_v >= 3.0:
            dmf_status = _bump_stage(dmf_status, "WATCH")
            dmf_checks.append("Repeat SDI15 test to verify pretreatment stability.")
    if sdi5_v is not None:
        dmf_obs["sdi_5"] = sdi5_v
        if sdi5_v >= 6.0:
            dmf_status = _bump_stage(dmf_status, "ELEVATED")
            dmf_checks.append("High SDI5 suggests rapid filter plugging; verify sample membrane.")
    if dmf_hrs is not None:
        dmf_obs["dmf_service_hours"] = dmf_hrs
        if dmf_hrs >= 48.0:
            dmf_status = _bump_stage(dmf_status, "ELEVATED")
            dmf_checks.append("Long DMF run length; review scheduled backwash log.")
        elif dmf_hrs >= 24.0:
            dmf_status = _bump_stage(dmf_status, "WATCH")
            dmf_checks.append("Track DMF differential pressure before next backwash.")
    if dmf_bw is not None:
        dmf_obs["dmf_backwash_count"] = dmf_bw
        if dmf_bw >= 4:
            dmf_status = _bump_stage(dmf_status, "ELEVATED")
            dmf_checks.append("Frequent backwashes indicate elevated upstream solids loading.")
        elif dmf_bw == 0:
            dmf_checks.append("Confirm whether zero backwashes reflect normal run or missing log.")
    if not dmf_checks:
        dmf_checks.append(
            "Enter manual SDI15/SDI5 and DMF run-hour logs to evaluate pretreatment."
            if dmf_status == "NOT_PROVIDED"
            else "Pretreatment DMF/SDI indicators within nominal range."
        )

    # Stage 3: Cartridge Filters
    cart_obs: dict[str, Any] = {}
    cart_checks: list[str] = []
    cart_status = "NOT_PROVIDED"
    if cart_dp is not None:
        cart_obs["cartridge_dp_bar"] = cart_dp
        cart_status = "OK"
        if cart_dp >= 1.5:
            cart_status = _bump_stage(cart_status, "CRITICAL")
            cart_checks.append("Cartridge ΔP >= 1.5 bar; verify element blinding/change-out SOP.")
        elif cart_dp >= 1.0:
            cart_status = _bump_stage(cart_status, "ELEVATED")
            cart_checks.append("Elevated cartridge ΔP; inspect housing and upstream SDI trend.")
        elif cart_dp >= 0.7:
            cart_status = _bump_stage(cart_status, "WATCH")
            cart_checks.append("Monitor cartridge ΔP climb rate over next 24 h.")
        else:
            cart_checks.append("Cartridge filter ΔP within nominal differential range.")
    else:
        cart_checks.append("Provide cartridge filter ΔP (bar) to isolate pre-RO restriction.")

    # Stage 4: RO Membranes
    ro_obs: dict[str, Any] = {}
    ro_checks: list[str] = []
    ro_status = "NOT_PROVIDED"
    if flow_d is not None or wrong_cip_risk_detected is not None:
        ro_status = "OK"
    if flow_d is not None:
        ro_obs["normalized_flow_delta_pct"] = flow_d
        if flow_d <= -10.0:
            ro_status = _bump_stage(ro_status, "CRITICAL")
            ro_checks.append("Normalized flow declined >= 10%; confirm sensors and pretreatment first.")
        elif flow_d <= -5.0:
            ro_status = _bump_stage(ro_status, "ELEVATED")
            ro_checks.append("Normalized flow declined >= 5%; review fouling hypotheses before CIP.")
        elif flow_d <= -3.0:
            ro_status = _bump_stage(ro_status, "WATCH")
            ro_checks.append("Minor normalized flow drift; continue monitoring ASTM D4516 trend.")
    if wrong_cip_risk_detected is not None:
        ro_obs["wrong_cip_risk_detected"] = bool(wrong_cip_risk_detected)
        if wrong_cip_risk_detected:
            ro_status = _bump_stage(ro_status, "WATCH")
            ro_checks.append("Wrong-CIP risk flagged: raw flow fell without matching normalized decline.")
    if not ro_checks:
        ro_checks.append(
            "Provide normalized flow delta or CIP screening flag to link RO impact."
            if ro_status == "NOT_PROVIDED"
            else "RO normalized membrane response stable."
        )

    stages = [
        {
            "stage": "intake",
            "label_en": "Marine Intake",
            "label_ar": "مأخذ المياه البحرية",
            "status": intake_status,
            "observed_inputs": intake_obs,
            "advisory_checks": intake_checks,
        },
        {
            "stage": "pretreatment_dmf_sdi",
            "label_en": "DMF / SDI",
            "label_ar": "الترشيح / SDI",
            "status": dmf_status,
            "observed_inputs": dmf_obs,
            "advisory_checks": dmf_checks,
        },
        {
            "stage": "cartridge_filters",
            "label_en": "Cartridge Filter",
            "label_ar": "فلاتر الخراطيش",
            "status": cart_status,
            "observed_inputs": cart_obs,
            "advisory_checks": cart_checks,
        },
        {
            "stage": "ro_membranes",
            "label_en": "RO Membrane",
            "label_ar": "أغشية التناضح العكسي",
            "status": ro_status,
            "observed_inputs": ro_obs,
            "advisory_checks": ro_checks,
        },
    ]

    # Earliest stage with ELEVATED or CRITICAL
    primary_origin = "indeterminate"
    for st in stages:
        if st["status"] in {"ELEVATED", "CRITICAL"}:
            primary_origin = st["stage"]
            break

    signal_map = {
        "turbidity_ntu": turb,
        "chlorophyll_ug_l": chl,
        "dissolved_oxygen_mg_l": do_val,
        "sdi_15": sdi15_v,
        "sdi_5": sdi5_v,
        "dmf_service_hours": dmf_hrs,
        "dmf_backwash_count": dmf_bw,
        "cartridge_dp_bar": cart_dp,
        "normalized_flow_delta_pct": flow_d,
    }
    input_coverage = [
        {"signal": key, "status": "supplied" if val is not None else "pending_manual_check"}
        for key, val in signal_map.items()
    ]
    supplied_count = sum(1 for item in input_coverage if item["status"] == "supplied")
    total_count = len(input_coverage)

    if primary_origin == "indeterminate":
        if supplied_count == 0:
            summary_en = "No upstream or membrane signals provided; root-cause origin is indeterminate pending manual checks."
            summary_ar = "لم يتم إدخال قراءات المأخذ أو المعالجة الأولية؛ أصل السبب الجذري غير محدد بانتظار الفحص اليدوي."
        else:
            summary_en = (
                f"No stage is currently ELEVATED or CRITICAL ({supplied_count}/{total_count} signals supplied). "
                "Continue routine cross-stage verification."
            )
            summary_ar = (
                f"لا توجد مرحلة حالياً بمستوى مرتفع أو حرج (تم توفير {supplied_count}/{total_count} إشارات). "
                "يُوصى بمواصلة المراقبة الروتينية."
            )
    else:
        origin_obj = next(st for st in stages if st["stage"] == primary_origin)
        summary_en = (
            f"Earliest elevated signal originates at {origin_obj['label_en']} ({origin_obj['status']}). "
            f"Based on {supplied_count}/{total_count} supplied signals; verify unprovided stages manually before acting."
        )
        summary_ar = (
            f"أبكر إشارة مرتفعة تظهر في مرحلة {origin_obj['label_ar']} ({origin_obj['status']}). "
            f"بناءً على {supplied_count}/{total_count} إشارات متوفرة؛ تحقّق من المراحل غير المُدخلة يدوياً قبل أي إجراء."
        )

    return {
        "stages": stages,
        "primary_origin_stage": primary_origin,
        "chain_summary_en": summary_en,
        "chain_summary_ar": summary_ar,
        "input_coverage": input_coverage,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }


def assess_marine_intake_risk(
    turbidity_ntu: float | None = None,
    chlorophyll_ug_l: float | None = None,
    oil_sheen_detected: bool = False,
    temp_c: float = 30.0,
    shutdown_hours: float = 0.0,
    dissolved_oxygen_mg_l: float | None = None,
    *,
    sdi_15: float | None = None,
    sdi_5: float | None = None,
    dmf_service_hours: float | None = None,
    dmf_backwash_count: int | None = None,
    cartridge_dp_bar: float | None = None,
    normalized_flow_delta_pct: float | None = None,
    wrong_cip_risk_detected: bool | None = None,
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

    cross_stage = build_cross_stage_root_cause(
        turbidity_ntu=turb,
        chlorophyll_ug_l=chl,
        oil_sheen_detected=bool(oil_sheen_detected),
        dissolved_oxygen_mg_l=do_val,
        sdi_15=sdi_15,
        sdi_5=sdi_5,
        dmf_service_hours=dmf_service_hours,
        dmf_backwash_count=dmf_backwash_count,
        cartridge_dp_bar=cartridge_dp_bar,
        normalized_flow_delta_pct=normalized_flow_delta_pct,
        wrong_cip_risk_detected=wrong_cip_risk_detected,
    )

    return {
        "overall_risk": overall,
        "inputs": {
            "turbidity_ntu": turb,
            "chlorophyll_ug_l": chl,
            "oil_sheen_detected": bool(oil_sheen_detected),
            "temp_c": temp,
            "shutdown_hours": shutdown,
            "dissolved_oxygen_mg_l": do_val,
            "sdi_15": _to_float(sdi_15),
            "sdi_5": _to_float(sdi_5),
            "dmf_service_hours": _to_float(dmf_service_hours),
            "dmf_backwash_count": _to_int(dmf_backwash_count),
            "cartridge_dp_bar": _to_float(cartridge_dp_bar),
        },
        "alerts": alerts,
        "recommended_human_checks": checks,
        "cross_stage_root_cause": cross_stage,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }
