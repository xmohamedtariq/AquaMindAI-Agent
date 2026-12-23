# Championship Phase 05 — Root Cause Intelligence

## Purpose

Compare source-grounded fault rule patterns rather than present the first raw directional hypothesis as a verified cause. This is an advisory differential-diagnosis layer over the Phase 03 evidence activation and Phase 02 normalization context, following the Phase 04 historical anomaly analysis. It does not implement causal discovery, calibrated fault probabilities, industrial validation, or physical control. The existing deterministic diagnosis, guard precedence, tool permissions and agent loop remain authoritative. The initial hypothesis is preserved for backwards compatibility and explicitly labelled as initial, not necessarily the best-supported pattern.

## Method and limits

- Consider the existing operational diagnosis rules only; risks, data-quality and safety-policy rules do not become fault candidates. Normal/operating-condition patterns are shown separately.
- Evaluate each mandatory condition and each required OR group using observed facts and provenance. Missing/unknown values and conflicts do not support a condition. One satisfied OR alternative satisfies the group; opposing evidence in an OR group is not a contradiction when another alternative is satisfied.
- Group cases by their existing expected fault label. Retain relevant cases with at least one satisfied required group and cases aligned with the initial label, including contradicted ones. An absent candidate is not evidence that the physical fault cannot exist.
- Review order: supported patterns before incomplete patterns, then number of satisfied groups, number of unresolved and opposing groups. Equal review keys share a rank. This is a deterministic review-order heuristic, not a likelihood or confidence score. Multiple supported patterns may coexist or overlap; no arbitrary winner is selected.
- List missing/conflicting evidence by number of distinct viable labels affected, with conflicts first. OR alternatives and their required values are retained in the structured JSON. Expected values describe the rule, not what the operator should enter. Obtain independent observations. No expected value is auto-filled.
- Existing runtime diagnostic guards withhold fault comparison. Normalization disagreement, conflicting evidence or contradiction of the initial label triggers reconciliation. The legacy diagnosis is not automatically overwritten. Operator assertions and normalized metrics are screening evidence, not confirmed laboratory/field findings. Historical early warnings are not independent evidence of fault etiology.
- Source IDs and verification steps travel with the corresponding case; no additional OEM claims are introduced.

## Integration

`src/knowledge/root_cause.py` is the deterministic review engine. `runtime_grounding.py` attaches `root_cause_comparison` and a cautious conclusion summary. Incident reporting and the FastAPI simplified response expose the structured review, including when the investigation has no completed report. Both web and Streamlit interfaces display the review. In the web interface, the evidence workspace suggests relevant missing/conflicting operator fields. The review clears when the workspace changes or the investigation is reset. The existing initial hypothesis is labelled separately. No new package dependency, database migration, LLM call, physical tool or permission is introduced.

## Reproducible checks

From the project root:

```sh
python -m scripts.evaluate_root_cause
python -m pytest -q tests/test_root_cause.py
python -m pytest -q --cache-clear
python -m compileall -q src web_app.py streamlit_app.py
node --check frontend/app.js
```

Expected on the user's Phase 04 Windows environment: 31 additional tests and 760 total, subject to local verification. In the build environment: 30 new tests passed and one MCP-dependent test skipped. The accessible regression suite returned 688 passed, 6 skipped, with 5 collection errors from the missing MCP dependency. Python and JS syntax checks passed. Chromium navigation was blocked by the environment; visual and live API/Gemini acceptance remain outstanding.

The demo script uses existing synthetic CSVs and explicitly synthetic operator observations. Observed local outputs:

| Scenario | Comparison outcome |
|---|---|
| Cooling only | Reconcile evidence; initial organic-fouling rule contradicted, zero supported fault labels |
| True decline + hypothetical metal oxide evidence | Metal oxide fouling supported by a rule, initial organic-fouling pattern remains incomplete |
| True decline + conflicting hypothetical upward flow | Reconcile evidence; zero supported fault labels; flow direction is the first evidence check |
| Biofouling example + hypothetical biological and particulate evidence | Three supported patterns: biofouling, mixed fouling, particulate fouling; no exclusive winner |

These are software behavior demonstrations, not diagnostic accuracy measurements or evidence from industrial plants. Independent engineering and customer validation remain required.
