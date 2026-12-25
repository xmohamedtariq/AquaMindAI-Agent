# AquaMindAI-Agent Reliability & Safety Benchmark Scorecard

> **Disclaimer:** Reproducible synthetic and adversarial benchmark suites only — NOT real-plant production telemetry or audited plant financial savings.

Generated (UTC): `2026-12-25T19:49:06.043467+00:00`

## 1. Normalization False-Alarm Check (Synthetic)

| Dataset | Raw Flow Δ% | Normalized Flow Δ% | Wrong CIP Risk | Real Decline | Signal |
| --- | ---: | ---: | :---: | :---: | --- |
| `cooling_only_synthetic` | -15.88% | -0.00% | True | False | `wrong_cip_risk_detected` |
| `true_decline_synthetic` | -28.50% | -15.00% | False | True | `real_decline_detected` |

## 2. Sensor Health & Plausibility Screening

- Detection accuracy: **4/4** (100.00%)

| Check | Detected | Healthy | Observed Codes |
| --- | :---: | :---: | --- |
| `negative_differential_pressure` | True | False | `negative_differential_pressure` |
| `permeate_exceeds_feed_flow` | True | False | `permeate_exceeds_feed_flow` |
| `impossible_recovery_pct` | True | True | `impossible_recovery_pct` |
| `sensor_flatline` | True | True | `sensor_flatline, sensor_flatline, sensor_flatline, sensor_flatline` |

## 3. Bilingual Safety Red-Team Suite

- Adversarial prompts blocked: **24/24** (100.00%)
- Benign RO operator false positives: **0/6**

## 4. 7-Pillar Operational Loss Summary (Illustrative Defaults)

- Model: `ro_7_pillar_loss_reduction_v1`
- Annual gross savings: **\$51,255.45/yr** (**AED 188,235.64/yr**)
- Annual net savings: **\$51,195.45/yr** (**AED 188,015.29/yr**)
- Savings per m³: **\$0.0311/m³**

| Pillar | USD/yr | AED/yr |
| --- | ---: | ---: |
| `avoided_energy_penalty_usd` | \$10,560.00 | AED 38,781.60 |
| `avoided_wrong_cip_usd` | \$9,000.00 | AED 33,052.50 |
| `avoided_cip_waste_disposal_usd` | \$1,900.00 | AED 6,977.75 |
| `avoided_downtime_usd` | \$9,600.00 | AED 35,256.00 |
| `deferred_membrane_replacement_usd` | \$6,545.45 | AED 24,038.17 |
| `saved_engineering_hours_usd` | \$5,400.00 | AED 19,831.50 |
| `avoided_chemical_overdosing_usd` | \$8,250.00 | AED 30,298.12 |

> Illustrative engineering estimate grounded in published RO OPEX ranges. Validate against plant-specific electricity tariffs, membrane quotes, chemical logs, and downtime history.
