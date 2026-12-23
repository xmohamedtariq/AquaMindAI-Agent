# Championship Phase 04 — Early Warning Intelligence

## Scope

A read-only time-series screening layer supplements (does not replace) the existing directional baseline anomaly detector. It is used by the agent's anomaly tool, reporting, adaptive planning, FastAPI dataset preview and Streamlit. The existing `anomaly_detected`, severity, comparisons and source-grounded diagnostic rules retain their semantics. New results live under `early_warning`.

## Method and evidence

- A fixed median reference detects deterioration without a rolling baseline silently following slow degradation. For a successfully screened Phase 02 normalization reference, the declared rows are used; otherwise the first five chronological readings are used and explicitly labelled `initial_window`. A reference is not proof of healthy operation.
- Each metric must have at least three valid, positive-median reference measurements. Every reference reading must be within the configured relative warning threshold of its median. No valid reference means unavailable, not healthy.
- Deterioration is `100 * (current/reference - 1)` for increasing metrics and its negative for decreasing metrics. Positive values mean deterioration. The default thresholds (5%, 10%) are illustrative detection settings, not manufacturer cleaning, alarm or shutdown limits. The anomaly tool's existing threshold arguments also configure temporal screening.
- A crossing becomes a sustained episode after three consecutive valid readings at or above the warning threshold; three consecutive readings at or above the critical threshold are required for the episode's peak confirmed severity to be critical. One or two crossings are pending until confirmed or returned below threshold. A transient episode means an unconfirmed crossing followed by a valid below-threshold reading; it does not establish sensor failure or benign operation.
- A stable median of the preceding three to five readings gives local context at episode onset. A same-direction step at least as large as the warning threshold is labelled `abrupt`; otherwise `sustained_drift`. If prior context is unavailable the onset is unknown. Labels are heuristics, not statistical proof of a change point or a physical fault.
- No future observations are used to confirm a past episode. A missing measurement or a gap greater than three times the median reference sampling interval closes an episode and resets the streak. An episode closed by a gap is not evidence of recovery. Invalid/latest missing readings are never replaced by older readings.
- Five raw metrics: observed permeate flow, calculated recovery, calculated salt passage, observed feed-to-concentrate pressure drop, and reported specific energy. Salt passage is more sensitive to changes in permeate salinity than a relative change in near-100% rejection. An explicit `specific_energy_kwh_m3` alias is supported, and disagreement with the canonical field is withheld. Assumes consistent units and one train; raw pressure drop is not normalized.
- Two additional metrics when Phase 02 normalization supports them: normalized permeate flow and normalized salt passage. A raw-only flow alert is identified as requiring reconciliation with operating conditions. It is not silently removed and does not establish the cause. Normalized and raw signals remain separately labelled. Co-occurring raw signals are descriptive and may be mathematically dependent (e.g. flow and recovery); they are not causal or independent evidence.
- Scan the latest 2,048 records (or all if fewer), with the initial reference retained. If truncated, earlier episode history is unavailable and an episode already active at the scan start has unknown onset. Display the last 90 observations per metric and the last five completed sustained episodes, plus any ongoing/pending episode. The scan assumes at least eight observations overall, sorted unique timezone-aware timestamps and a contiguous reference. Charts are indexed by reading, not elapsed time, and break lines at gaps.

## Reproduce the synthetic demonstration

```powershell
python scripts/generate_early_warning_demo.py
python -m pytest -q tests/test_early_warning.py
```

| Data | Legacy directional anomaly | Advanced observed flow result |
| --- | --- | --- |
| `early_warning_gradual_synthetic.csv` | Yes | 12% final deterioration, sustained drift; threshold at 00:55 UTC, confirmation at 01:05 UTC on Dec 2 |
| `early_warning_recovered_synthetic.csv` | No | Abrupt 12% historical episode confirmed at 00:35 UTC, below threshold at the end |
| `early_warning_transient_synthetic.csv` | No | One unconfirmed transient crossing, no sustained episode |
| `normalization_cooling_only_synthetic.csv` | Observed signals | Observed flow alert not supported by normalized flow |
| `normalization_true_decline_synthetic.csv` | Observed signals | Normalized flow deterioration of 15% in the simulation |

All five cases are synthetic; these are not measured industrial results or an estimate of field sensitivity, false-alarm rate, lead time or commercial savings.

## UI acceptance

Run `python -m uvicorn web_app:app --host 127.0.0.1 --port 8001`, open the local page and hard-refresh. Select the synthetic cases above. Expand **Early Warning Intelligence**; review relative changes, metric statuses, trend threshold lines and episode timestamps. Run an agent investigation; for a recovered episode, confirm the report distinguishes the historical episode from a current alert. Try a dataset with missing normalization inputs and verify unavailable metrics are not treated as healthy. Verify safety refusal and existing diagnosis examples remain intact.

## Boundaries and remaining work

This is batch analysis of uploaded historical records, not a continuously streaming alarm service, calibrated predictive maintenance model, fault classifier or certified industrial control system. Thresholds are configurable through the existing Python anomaly-tool arguments; per-site persistence, reference management, live alarms and UI settings are not implemented. Time-series screening adds advisory observations and cannot authorize cleaning, valve changes, setpoint changes or other physical actions. The adaptive planner keeps contextual retrieval for current pending/sustained screening signals when the old detector has no actionable pattern. Legacy diagnostic rules may still differ from early warning findings; report these separately for engineer verification. Independent validation with real labelled measurements, alarm burden and operational lead-time studies is still required.
