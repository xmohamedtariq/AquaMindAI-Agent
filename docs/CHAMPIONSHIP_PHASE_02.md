# Championship Phase 02 — RO Performance Normalization

## Status and scope

Reference-based, deterministic engineering screening, integrated into the existing KPI tool, source-grounded diagnosis context, incident report, FastAPI dataset summary, browser dashboard, and Streamlit result view. This does not introduce a new permission, control tool, provider call, or agent turn. Existing anomaly and fault rules still operate on observed measurements. A contradiction is exposed for engineering review; it does not automatically revoke or confirm a hypothesis or bypass a safety guard. Normalization is not a certified OEM performance calculation, a contractual test, or industrial validation.

## CSV contract

Use the same RO train throughout one CSV. The operator is responsible for selecting a known stable reference period, confirming units and gauges, and ensuring comparable equipment and operating mode. Required columns:

| Column | Unit or meaning |
|---|---|
| timestamp | Unique, chronological, timezone-aware timestamp (validation converts to UTC) |
| normalization_units | Exact declaration `bar;m3/h;mg/L;C` on every row |
| normalization_reference | `1` on at least three contiguous initial reference rows, `0` on all subsequent rows |
| temperature | Celsius |
| feed_pressure, concentrate_pressure, permeate_pressure | Gauge bar with same datum |
| feed_flow, permeate_flow, concentrate_flow | m3/h |
| feed_tds, permeate_tds | mg/L, not conductivity |

Do not add a units declaration or missing sensor values to legacy files without independently confirming them. The reference target is the first declared row; comparison baseline is the median of the normalized reference rows. Reference stability checks use 1 C and 5% screening tolerances on flow, TDS, effective driving pressure and normalized flow. These are application QA tolerances, not manufacturer operating limits. At least one later comparison row is needed. Invalid reference rows disable normalization. Invalid comparison rows are excluded with reasons; an invalid latest row produces no current result. The pre-existing validator may sort records and recover duplicate/invalid timestamps; review the validation output before interpreting results. Baseline stability does not certify that the membrane was healthy. Legacy KPIs remain available without the new fields.

## Method and limitations

Primary reference: DuPont FilmTec RO/NF Technical Manual, form 45-D01504-en, section 5.6.6, equations 72–78. https://www.dupont.com/content/dam/water/amer/us/en/water/public/documents/en/RO-NF-FilmTec-Manual-45-D01504-en.pdf

- Recovery Y = Qp / Qf; average feed-concentrate TDS = Cf * -ln(1-Y)/Y (Eq. 77).
- TCF uses the piecewise coefficients 3020 below 25 C and 2640 at or above 25 C (Eq. 73–74).
- Osmotic pressure is estimated from TDS (Eq. 75–76). Rev. 20 contains a duplicated less-than sign for the high-salinity branch; the older Rev. 8 manual and Rev. 10 excerpt 45-D01616-en specify greater than 20,000 mg/L. This implementation uses the high branch at equality as a documented convention. See https://www.dupont.com/content/dam/dupont/amer/us/en/water-solutions/public/documents/en/RO-NF-FilmTec-Plant-Performance-Norm-Manual-Exc-45-D01616-en.pdf and https://kh.aquaenergyexpo.com/wp-content/uploads/2022/09/FilmTec%E2%84%A2-Reverse-Osmosis-Membrane-technical-manual.pdf (p. 142).
- Flow effective driving pressure D = Pf - (Pf-Pc)/2 - Pp - pi_fc. Normalized flow = Qp * D_ref/D_actual * TCF_ref/TCF_actual (Eq. 72). Reported net driving pressure includes permeate osmotic pressure D + pi_p.
- Normalized permeate TDS = Cp * NDP_actual/NDP_ref * Cfc_ref/Cfc_actual (Eq. 78); normalized salt passage (%) = 100 * normalized permeate TDS / reference feed TDS.
- Differential pressure remains observed. Its comparability flag requires temperature within 1 C and feed/concentrate flows within 5% of reference medians; this is not a viscosity or spacer-specific pressure-drop correction.
- Screening constraints: 5–45 C, pressures 0–120 bar with consistent ordering, recovery 1–85%, TDS within declared bounds (feed <=70,000 mg/L, average concentration <=100,000 mg/L), flow balance within 5%, flow effective driving pressure >=1 bar. These bounds limit numerical extrapolation; they are not permission to operate equipment at these values. The simplified osmotic model is not valid for all ionic compositions, membrane types, or stage arrangements. Use OEM-specific methods and independent validation before consequential decisions.
- Advisory compares raw and normalized flow against a 5% screening threshold. It does not modify fault-rule outputs, operating setpoints, or physical controls. It is a deterministic signal, not a confidence score. No unsupported maintenance action is authorized.

## Reproducible synthetic evidence

`python scripts/generate_normalization_demo.py` regenerates the two CSV files under `data/`. They are constructed simulations, not field telemetry, not independent validation and not a claim about customer outcomes.

| File | Observed flow change | Normalized flow change |
|---|---:|---:|
| normalization_cooling_only_synthetic.csv | -15.8811% | 0.0% |
| normalization_true_decline_synthetic.csv | -28.4989% | -15.0% |

Both begin with 45 m3/h at 25 C, then cool to 20 C. The second imposes an additional 15% permeability decline. The synthetic generator deliberately holds recovery and effective driving pressure fixed; it is not a full plant simulator. The original scenario manifest remains unchanged; these are separate demonstrations of normalization.

## Verification

```powershell
python -m pytest -q tests/test_normalization.py
python -m pytest -q --cache-clear
python -m compileall -q src web_app.py streamlit_app.py
node --check frontend/app.js
```

48 normalization tests passed in the packaging environment; two additional API integration tests require MCP, which was absent in that environment. 580 tests passed with the five existing MCP-dependent test modules excluded. Do not report the complete suite as passed until it has run on the target system. Original Phase 01 baseline reported by the operator: 598 tests passed. With all 50 added cases collected and passing, the expected total is 648.

Manual checks: start the web server with `python -m uvicorn web_app:app --host 127.0.0.1 --port 8000`, select each synthetic dataset, compare observed and normalized flow in the new dashboard panel, then request a performance investigation. Check the advisory and report evidence (when a report is generated). Select a legacy dataset to check its normal KPI panel and the normalization-unavailable message. Verify that no unsupported action is executed. Test Streamlit separately with `python -m streamlit run streamlit_app.py`. Live Gemini, browser rendering, full MCP-dependent suite, OEM calculation cross-check, and real plant validation are still required.
