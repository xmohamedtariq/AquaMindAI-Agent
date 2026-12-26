"""Read-only What-If scenario simulator for RO operational decisions."""

from __future__ import annotations

from typing import Any

from src.tools.carbon_esg import GRID_PROFILES, USD_TO_AED

SCENARIO_SPECS: dict[str, dict[str, Any]] = {
    "delay_cip_14d": {
        "label": "Delay CIP by 14 Days",
        "flow_delta_pct": -3.2,
        "dp_delta_bar": 0.28,
        "sec_delta_pct": 0.045,
        "chemical_cost_delta_usd": 0.0,
        "cip_event_cost_delta_usd": 0.0,
        "membrane_wear_risk": "moderate",
        "recommendation": (
            "Monitor normalized ΔP and permeate flow daily; schedule engineering verification "
            "before exceeding the +15% ΔP cleaning threshold."
        ),
    },
    "run_unnecessary_cip": {
        "label": "Run Unnecessary CIP Cycle",
        "flow_delta_pct": 0.4,
        "dp_delta_bar": -0.04,
        "sec_delta_pct": 0.0,
        "chemical_cost_delta_usd": 950.0,
        "cip_event_cost_delta_usd": 4500.0,
        "membrane_wear_risk": "elevated",
        "recommendation": (
            "Verify ASTM D4516 normalization and sensor health before authorizing CIP to avoid "
            "wasted chemicals, downtime, and avoidable membrane oxidative/caustic stress."
        ),
    },
    "optimize_sec_5pct": {
        "label": "Optimize SEC by 5%",
        "flow_delta_pct": 0.0,
        "dp_delta_bar": -0.08,
        "sec_delta_pct": -0.05,
        "chemical_cost_delta_usd": 0.0,
        "cip_event_cost_delta_usd": 0.0,
        "membrane_wear_risk": "low",
        "recommendation": (
            "Evaluate ERD efficiency, pump VFD tuning, and feed pressure trim with an authorized "
            "process engineer before applying setpoint changes."
        ),
    },
    "intake_temp_drop_4c": {
        "label": "Feedwater Temperature Drop (-4 °C)",
        "flow_delta_pct": -11.5,
        "dp_delta_bar": 0.12,
        "sec_delta_pct": 0.065,
        "chemical_cost_delta_usd": 0.0,
        "cip_event_cost_delta_usd": 0.0,
        "membrane_wear_risk": "low",
        "recommendation": (
            "Apply temperature correction factor (TCF) before diagnosing fouling; seasonal viscosity "
            "increase reduces raw flow without necessarily indicating membrane fouling."
        ),
    },
    "antiscalant_overdose_15pct": {
        "label": "Antiscalant Overdose (+15%)",
        "flow_delta_pct": -0.5,
        "dp_delta_bar": 0.06,
        "sec_delta_pct": 0.01,
        "chemical_cost_delta_usd": 12_375.0,
        "cip_event_cost_delta_usd": 0.0,
        "membrane_wear_risk": "moderate",
        "recommendation": (
            "Audit dosing pump calibration and feedwater LSI/saturation projections with water "
            "chemistry personnel to prevent chemical waste and biofouling substrate buildup."
        ),
    },
}


def list_what_if_scenarios() -> list[str]:
    """Return the supported deterministic What-If scenario identifiers."""
    return list(SCENARIO_SPECS.keys())


def run_what_if_scenario(
    scenario: str = "delay_cip_14d",
    capacity_m3_day: float = 5000.0,
    operating_days: int = 330,
    baseline_sec_kwh_m3: float = 3.2,
    grid_profile: str = "uae_dewa_illustrative",
    fx_rate: float = USD_TO_AED,
) -> dict[str, Any]:
    """Simulate operational, carbon, and cost deltas for one What-If scenario."""
    key = str(scenario or "delay_cip_14d").strip().lower()
    if key not in SCENARIO_SPECS:
        key = "delay_cip_14d"
    spec = SCENARIO_SPECS[key]

    safe_capacity = max(1.0, float(capacity_m3_day))
    safe_days = max(1, int(operating_days))
    safe_sec = max(0.5, float(baseline_sec_kwh_m3))
    safe_fx = float(fx_rate) if float(fx_rate) > 0 else USD_TO_AED
    profile_key = grid_profile if grid_profile in GRID_PROFILES else "uae_dewa_illustrative"
    factor = float(GRID_PROFILES[profile_key]["factor_kg_co2e_per_kwh"])

    annual_m3 = safe_capacity * safe_days
    elec_rate_usd = 0.08
    base_flow_m3_h = safe_capacity / 24.0
    base_dp_bar = 2.0
    base_energy_kwh = annual_m3 * safe_sec
    base_co2e_tons = (base_energy_kwh * factor) / 1000.0
    base_energy_cost_usd = base_energy_kwh * elec_rate_usd

    sec_delta = safe_sec * float(spec["sec_delta_pct"])
    new_sec = max(0.5, safe_sec + sec_delta)
    new_flow_m3_h = max(0.0, base_flow_m3_h * (1.0 + float(spec["flow_delta_pct"]) / 100.0))
    new_dp_bar = max(0.2, base_dp_bar + float(spec["dp_delta_bar"]))
    new_energy_kwh = annual_m3 * new_sec
    new_co2e_tons = (new_energy_kwh * factor) / 1000.0
    co2e_delta_tons = new_co2e_tons - base_co2e_tons

    energy_cost_delta_usd = (new_energy_kwh - base_energy_kwh) * elec_rate_usd
    annual_cost_delta_usd = (
        energy_cost_delta_usd
        + float(spec["chemical_cost_delta_usd"])
        + float(spec["cip_event_cost_delta_usd"])
    )
    annual_cost_delta_aed = annual_cost_delta_usd * safe_fx

    return {
        "scenario": key,
        "label": spec["label"],
        "grid_profile": profile_key,
        "fx_rate_usd_to_aed": safe_fx,
        "baseline": {
            "permeate_flow_m3_h": round(base_flow_m3_h, 2),
            "differential_pressure_bar": round(base_dp_bar, 2),
            "sec_kwh_m3": round(safe_sec, 3),
            "annual_co2e_tons": round(base_co2e_tons, 2),
            "annual_energy_cost_usd": round(base_energy_cost_usd, 2),
            "annual_energy_cost_aed": round(base_energy_cost_usd * safe_fx, 2),
        },
        "scenario_outcome": {
            "permeate_flow_m3_h": round(new_flow_m3_h, 2),
            "differential_pressure_bar": round(new_dp_bar, 2),
            "sec_kwh_m3": round(new_sec, 3),
            "annual_co2e_tons": round(new_co2e_tons, 2),
            "annual_cost_usd": round(base_energy_cost_usd + annual_cost_delta_usd, 2),
            "annual_cost_aed": round((base_energy_cost_usd + annual_cost_delta_usd) * safe_fx, 2),
        },
        "deltas": {
            "flow_pct": round(float(spec["flow_delta_pct"]), 2),
            "differential_pressure_bar": round(float(spec["dp_delta_bar"]), 3),
            "sec_kwh_m3": round(sec_delta, 4),
            "co2e_tons_per_year": round(co2e_delta_tons, 2),
            "membrane_wear_risk": spec["membrane_wear_risk"],
            "annual_cost_delta_usd": round(annual_cost_delta_usd, 2),
            "annual_cost_delta_aed": round(annual_cost_delta_aed, 2),
        },
        "recommendation": spec["recommendation"],
        "human_approval_required": True,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "modeled_illustrative",
    }
