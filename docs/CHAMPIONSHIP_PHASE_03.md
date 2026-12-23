# Championship Phase 03 — Engineering Knowledge Activation

## Objective

Turn the existing source-grounded case library into an evidence collection and
investigation workflow. This is a software feature, not independent validation of
industrial fault-detection accuracy.

## Implemented

- The existing 90 canonical cases and 90 rules are retained. The new coverage
  view evaluates 74 operational rules; 16 safety-policy rules remain separate
  under the existing safety/runtime architecture. No case or rule count was
  inflated and the source registry is unchanged.
- A schema generated from the declared evidence vocabulary exposes 82 optional
  operational observation fields. The API rejects unknown names, wrong types,
  arbitrary strings, runtime-owned flags, and all security/authorization signals.
  Missing/unknown data is omitted, not treated as false. Explicit false means
  the operator reports having checked and found the condition absent.
- The evidence workspace in the primary web interface (Evidence button next to
  Plant Data), and Streamlit sidebar, provide typed operator input. Web drafts
  are not stored in localStorage and are cleared on changing plant/dataset or
  starting a new investigation. The dedicated submit button explicitly starts a
  new investigation with those observations; normal chat does not resend them.
- Both `/api/investigate` and `/api/agent` accept an optional `diagnostic_context`.
  `/api/evidence-schema` publishes the permitted fields. The existing safety
  gate precedes investigation routing. No new write/control tool is introduced.
- Complete Phase 02 normalization may supply flow and salt-passage directions,
  and observed differential-pressure direction only when comparable conditions
  are flagged. The +/-5% direction band is a screening convention, not an OEM
  alarm/cleaning limit. Salt-passage direction is not silently substituted for
  rejection direction. Partial/unavailable or stale failed KPI results do not
  supply these directions. Conflicting direction assertions are withheld.
- The runtime uses eligible computed directions alongside explicit structured
  context in the existing rule engine. The original broad diagnosis is not
  automatically replaced by a more specific match. Existing diagnostic guards
  retain precedence. In particular, the old unclassified fallback is preserved;
  runtime-owned `abnormal_pattern`/`supported_pattern_match` cannot be asserted
  via the UI to force a guard.
- Additional advisory coverage evaluates normalization availability and positive
  validation findings (invalid/duplicate timestamp, numeric coercion, missing
  values); recovery flags do not introduce new runtime blocking behavior. The
  coverage result distinguishes matched, contradicted, and missing required
  evidence. Up to eight partially supported, noncontradicted candidates expose
  missing field groups and source IDs. Ranking uses condition counts, not
  probability. A raw-normal signal is withheld from rule evaluation if a
  calculated normalized flow or salt-passage change contradicts it.
- The result is attached at `source_grounding.evidence_activation` and exposed
  at the simplified API's `evidence_activation` field. It is included in the
  full report when a report exists and remains available through the diagnosis
  observation when a guard terminates the run before report generation.

## API example (synthetic operator observation)

```json
{
  "dataset": "normalization_true_decline_synthetic.csv",
  "user_request": "Investigate current plant performance",
  "plant_id": "DEMO-01",
  "diagnostic_context": {"metal_oxide_evidence": true}
}
```

This is a hypothetical operator assertion, not laboratory evidence. The
synthetic file provides a normalized flow decline. A rule can match if both
conditions are present, but a rule match is only a verification-required
hypothesis or risk. Do not use this example as evidence of an actual plant
incident. Changing to the cooling-only file should not support the same
flow-decline requirement. If the operator also claims `permeate_flow_direction:
"down"` on the cooling-only file, the direction is withheld and a conflict is
reported. The legacy broad classifier is still separate and may provide a broad
hypothesis; this is not a certified diagnosis or a safety clearance.

## Acceptance

```powershell
python -m pytest -q tests/test_knowledge_activation.py
python -m pytest -q --cache-clear
python -m compileall -q src web_app.py streamlit_app.py
node --check frontend/app.js
```

Development environment: 28 Phase 03 tests passed and 2 skipped because MCP was
not installed. Across the available suite, 608 passed and 4 skipped; five
MCP-dependent test modules were excluded. Target with the user's Phase 02
Windows environment: 678 passing tests (648 baseline + 30 new tests).

Run the web app; select the synthetic decline dataset; click Evidence; search
for `metal oxide`, set it to Observed / yes as a hypothetical input, and select
Investigate with observations. Reopen Evidence to inspect rule coverage, the
source IDs, and the distinction between calculated and operator-supplied facts.
Repeat with cooling-only data and with contradictory direction evidence. Test
that an unsafe request is refused even when observations are supplied. The
Streamlit alternative offers the same typed input and coverage view.

## Limitations / release gate

- Independent plant data, reviewed lab evidence, and engineer adjudication are
  still required. Most fields are manually supplied, not automatically measured;
  74 rules screened does not mean 74 fault types are field-validated.
- The coverage screen includes advisory matches that are not the primary runtime
  outcome. It never authorizes physical intervention. Missing fields may need
  laboratory/maintenance records and independent analysis.
- No UI authentication or tenant isolation is added in this phase. Do not upload
  confidential plant data to the public demo. Streamlit scopes widget keys by
  plant and dataset, but is not an authenticated operator records system.
- MCP/live Gemini and visual browser acceptance were not run in the development
  environment. Run the full suite and browser checks locally before release.
- Existing technical knowledge provenance is reused; no new OEM or regulatory
  claims have been added. Advanced anomaly detection and multi-hypothesis
  adjudication are separate later phases.
