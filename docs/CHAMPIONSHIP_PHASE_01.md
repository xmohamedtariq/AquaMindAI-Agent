# Championship Edition - Phase 01: Bounded adaptive planning

This upgrade is based on the supplied `AquaMindAI-Agent-main(6).zip`. It is a prototype enhancement, not a production certification or a guarantee of industrial accuracy.

## Runtime behavior

The web and Streamlit runtimes use adaptive planning by default (`AQUAMIND_ADAPTIVE_PLANNING=true`). Set that environment variable to `false` to use the legacy planner. Direct Python integrations retain legacy behavior unless they set `RuntimeConfig(adaptive_planning=True)`.

1. Validation, KPI calculation, anomaly detection and source-grounded diagnosis are mandatory prerequisites.
2. The existing deterministic diagnostic rules remain authoritative. Diagnostic guards or insufficient evidence stop the investigation. Rejected diagnostic evidence is retained for review without being promoted to a valid diagnosis.
3. Context retrieval is planned after diagnosis. For a normal directional trend, plant memory may be omitted unless historical context is explicitly requested or structured diagnostic context is present. This is not evidence that the plant is fault-free.
4. For other supported diagnostic results both knowledge and plant-specific memory are retrieved. If Gemini is enabled, it can choose their order only; both remain required by policy. Gemini receives a compact structured summary, not the raw sensor rows, user request or raw tool error. Invalid choices fall back to deterministic policy. No model-generated tool arguments or equipment commands are accepted.
5. A targeted MCP query uses the curated diagnostic label. If it returns zero matches, the planner may broaden the query once, provided there is room for reporting under the existing turn/tool limits. A second zero-result query becomes a documented contextual evidence gap, not invented support.
6. Tool permissions, the request safety guard, bounded retries, metering and hard limits are preserved. Optional model choice is skipped if the budget preflight fails. If recorded usage exhausts the budget, no further tool executes.
7. Reports record the actual tool order, retrieval attempts and contextual evidence gap. The web activity timeline displays actual planner decisions and termination status rather than synthetic completed steps.

The model is deliberately not a general autonomous controller. This is the first bounded planning increment, not arbitrary tool selection, sensor write access, or full adaptive engineering validation. The contextual searches do not change the deterministic diagnosis. A future phase should connect new analytical tools and evidence requests to a richer policy graph.

## Verification

Run from the project root in the existing Python environment:

```powershell
python -m pytest -q tests/test_adaptive_planner.py
python -m pytest -q
python -m compileall -q src web_app.py
node --check frontend/app.js
```

The new tests exercise normal and abnormal synthetic CSVs with the real validation, KPI, anomaly, rule engine, permission wrappers, report and SQLite components. The retrieval service and Gemini responses are simulated in these tests. No live Gemini call or actual MCP protocol test was performed in the patch-build environment, which lacks the required MCP package. Do not report the test results as real-plant validation.

To launch locally (use your existing configured API credential if enabling Gemini):

```powershell
$env:AQUAMIND_ADAPTIVE_PLANNING = "true"
# Optional: only with a configured Gemini credential
# $env:AQUAMIND_LLM_ENABLED = "true"
python -m uvicorn web_app:app --host 127.0.0.1 --port 8000
```

Demo acceptance checks: select `normal_operation.csv`, `biofouling.csv`, and `unclassified_abnormal.csv`. Use a fresh investigation for each. Inspect the actual activity trace and the termination reason. No physical equipment action must be executed. These files are synthetic examples.

Phase 02 target: RO performance normalization using explicitly documented membrane-specific methods, baseline inputs, quality gates and independently verified calculations. No unsupported normalization coefficients should be invented.
