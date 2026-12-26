"""Scope 2 ESG & carbon avoidance estimator for RO desalination operations.

All grid emission factors are explicitly labeled illustrative engineering
references and must be replaced with audited utility factors before external
ESG disclosure.
"""

from __future__ import annotations

from typing import Any

USD_TO_AED = 3.6725

GRID_PROFILES: dict[str, dict[str, Any]] = {
    "uae_dewa_illustrative": {
        "factor_kg_co2e_per_kwh": 0.4041,
        "label": "UAE / DEWA Grid (Illustrative)",
    },
    "gcc_average_illustrative": {
        "factor_kg_co2e_per_kwh": 0.55,
        "label": "GCC Grid Average (Illustrative)",
    },
    "global_average_illustrative": {
        "factor_kg_co2e_per_kwh": 0.475,
        "label": "Global Grid Average (Illustrative)",
    },
}

_CO2E_TONS_PER_AVOIDED_CIP = 0.85  # Illustrative embodied chemical & waste factor per CIP cycle


def estimate_carbon_esg(
    annual_production_m3: float = 1_650_000.0,
    sec_kwh_m3: float = 3.2,
    avoided_sec_saving_pct: float = 0.04,
    avoided_wrong_cips: int = 3,
    grid_profile: str = "uae_dewa_illustrative",
    carbon_price_usd_per_ton: float = 25.0,
    fx_rate: float = USD_TO_AED,
) -> dict[str, Any]:
    """Estimate Scope 2 emissions, avoided CO2e, and illustrative carbon value."""
    safe_prod = max(0.0, float(annual_production_m3))
    safe_sec = max(0.0, float(sec_kwh_m3))
    safe_saving = max(0.0, min(0.5, float(avoided_sec_saving_pct)))
    safe_cips = max(0, int(avoided_wrong_cips))
    safe_price = max(0.0, float(carbon_price_usd_per_ton))
    safe_fx = float(fx_rate) if float(fx_rate) > 0 else USD_TO_AED

    profile_key = str(grid_profile or "uae_dewa_illustrative").strip().lower()
    if profile_key not in GRID_PROFILES:
        profile_key = "uae_dewa_illustrative"
    profile_info = GRID_PROFILES[profile_key]
    factor = float(profile_info["factor_kg_co2e_per_kwh"])

    annual_energy_kwh = safe_prod * safe_sec
    baseline_co2e_tons = (annual_energy_kwh * factor) / 1000.0
    co2e_kg_per_m3 = safe_sec * factor

    avoided_energy_kwh = annual_energy_kwh * safe_saving
    energy_co2e_avoided_tons = (avoided_energy_kwh * factor) / 1000.0
    cip_chemical_co2e_avoided_tons = safe_cips * _CO2E_TONS_PER_AVOIDED_CIP
    total_co2e_avoided_tons = energy_co2e_avoided_tons + cip_chemical_co2e_avoided_tons

    carbon_val_usd = total_co2e_avoided_tons * safe_price
    carbon_val_aed = carbon_val_usd * safe_fx

    return {
        "grid_profile": profile_key,
        "grid_profile_label": profile_info["label"],
        "grid_factor_kg_co2e_per_kwh": factor,
        "annual_production_m3": round(safe_prod, 2),
        "sec_kwh_m3": round(safe_sec, 4),
        "annual_energy_kwh": round(annual_energy_kwh, 2),
        "annual_energy_saved_kwh": round(avoided_energy_kwh, 2),
        "baseline_co2e_tons": round(baseline_co2e_tons, 2),
        "co2e_kg_per_m3": round(co2e_kg_per_m3, 4),
        "energy_co2e_avoided_tons": round(energy_co2e_avoided_tons, 2),
        "cip_chemical_co2e_avoided_tons": round(cip_chemical_co2e_avoided_tons, 2),
        "total_co2e_avoided_tons": round(total_co2e_avoided_tons, 2),
        "avoided_co2e_tonnes": round(total_co2e_avoided_tons, 2),
        "carbon_price_usd_per_ton": round(safe_price, 2),
        "estimated_carbon_value_usd": round(carbon_val_usd, 2),
        "estimated_carbon_value_aed": round(carbon_val_aed, 2),
        "fx_rate_usd_to_aed": safe_fx,
        "esg_summary": (
            f"Illustrative Scope 2 estimate using {profile_info['label']} ({factor} kg CO2e/kWh): "
            f"{total_co2e_avoided_tons:,.2f} tCO2e/yr avoided ({carbon_val_usd:,.2f} USD / "
            f"{carbon_val_aed:,.2f} AED). Not a certified GHG inventory; validate against audited utility factors."
        ),
        "available_profiles": {k: v["factor_kg_co2e_per_kwh"] for k, v in GRID_PROFILES.items()},
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "modeled_illustrative",
    }
