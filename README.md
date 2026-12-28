<div align="center">

<!-- Optional: once you save your Permeate Crest SVG/PNG to docs/assets/permeate-crest.svg, uncomment the line below -->
<!-- <img src="./docs/assets/permeate-crest.svg" alt="AquaMind PERMEATE CREST" width="88" height="88" /> -->

# AQUAMIND AI AGENT

### **The Read-Only Intelligence Layer for RO Operations**

**PERMEATE CREST · PURE PRECISION · نقاء دقيق**

*Transforming limited operational CSV data into explainable, auditable desalination diagnostics.*

[[https://img.shields.io/badge/PRODUCTION_UI-Vercel-072D3A?style=for-the-badge&logo=vercel&logoColor=white]](https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/)
[[https://img.shields.io/badge/INTERACTIVE_DEMO-Streamlit-0B8FAC?style=for-the-badge&logo=streamlit&logoColor=white]](https://aquamindai-agent.onrender.com/)
[[https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white]](https://www.python.org/)
[[https://img.shields.io/badge/Tests-822%2F822_PASSED-1FA88A?style=for-the-badge&logo=pytest&logoColor=white]](./tests)
[[https://img.shields.io/badge/Coverage-100.00%25_(4%2C526_stmts]-1FA88A?style=for-the-badge)](./tests)
[[https://m8ven.ai/badge/mcp/xmohamedtariq/aquamindai-agent]](https://m8ven.ai/mcp/xmohamedtariq/aquamindai-agent?s=readme)

**Read-Only Advisory · ASTM D4516-19a-Based · Bilingual EN/AR · MCP-Enabled · SHA-256 Hash Chain Verified**

[Launch Live Prototype](https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/) ·
[Open Streamlit Demo](https://aquamindai-agent.onrender.com/) ·
[Agent Specification](./agent_spec.md) ·
[Demo Guide](./DEMO.md) ·
[Cost Analysis](./cost_analysis.md) ·
[Showcase](https://xmohamedtariq.github.io/AquaMindAI-Agent-Showcase/)

<sub>Dubai Chamber of Digital Economy · Create AI Agents Championship 2026–2027 · Category: <strong>Best Business AI Agent</strong> · Status: <strong>Working Prototype (Field Validation Pending)</strong></sub>

</div>

---

## Executive Summary

**AquaMindAI-Agent** is a bounded, read-only AI operations agent designed to help reverse-osmosis (RO) desalination engineers investigate performance drift and upstream intake disturbances with auditable, deterministic calculations.

It is **not** a general-purpose chatbot, and it has **no PLC/SCADA write capability** in the current prototype.

```text
CSV / API Input → Safety Guard → Sensor Health → ASTM D4516-19a-Based Normalization
→ Marine-to-Membrane Root Cause → Evidence Sufficiency Score → SHA-256 Hash Chain
→ Bilingual EN/AR Classic Lab Report (or Abstention Certificate) → Human Sign-Off
```

> **Core Operational Hypothesis:** *Can an RO engineer get a useful preliminary diagnostic from limited shift-level CSV data before investing in a full 12-month seasonal operating dataset integration?*

---

## Live Experiences

| Surface | Purpose | Access |
| :--- | :--- | :--- |
| **Production Web UI (Vercel)** | 50/50 split-screen Entry / 1-click **Judge Demo** + responsive 5-tab bilingual (`EN/AR`, `USD/AED`) workspace & Classic Lab Report export | [Open on Vercel →](https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/) |
| **Interactive Demo (Render / Streamlit)** | Direct autonomous investigation loop, scenario execution & capstone walkthrough | [Open Streamlit →](https://aquamindai-agent.onrender.com/) |

Both experiences share the same safety boundaries, deterministic engineering tools, knowledge retrieval, and runtime verification logic.

---

## What's New — Championship v2.3

### 1. Redesigned Bilingual Marine Intelligence UI (`frontend/`)
- **50/50 Split-Screen Entry View:** Bright architectural marine-glass brand panel paired with a clean sign-in form and 1-click **`Continue as Judge / Guest Demo`** access (fully responsive across Desktop, iPad/Tablet, and Mobile).
- **5 Live Operational Tabs:**
  1. `Operations & Diagnosis` — KPI strip, Evidence Sufficiency Score, scenario presets, execution trace, dual-line Raw vs. Normalized SVG chart, and Day-1 CSV upload.
  2. `Marine Intake & Sensors` — 6 editable pretreatment inputs, 4-node horizontal Cross-Stage Root Cause Chain, sensor health table, and virtual soft sensors.
  3. `Forecast & What-If` — 10-domain forecast view + 5 What-If trade-off scenarios (`HUMAN APPROVAL REQUIRED`).
  4. `ROI & Carbon ESG` — Interactive Gross vs. Net savings-recovery sensitivity (`USD` / `AED`) + Scope 2 carbon profile.
  5. `Audit & Safety` — `SHA-256 HASH CHAIN VERIFIED` verifier with tamper detection test, Abstention Certificate simulator, and safety suite stats.
- Full **`EN / AR` (`LTR / RTL`)**, **`USD / AED`**, and **`Light / Dark`** theme switching.

### 2. Four Competitive-Edge Modules
- **Cross-Stage Marine-to-Membrane Root Cause** (`src/tools/marine_intake_guard.py`) — links `Intake Turbidity → DMF / SDI → Cartridge ΔP → RO Membranes` (supports optional `sdi_15`, `sdi_5`, `dmf_service_hours`, `dmf_backwash_count`, and `cartridge_dp_bar`).
- **Explainability & Execution Trace** (`src/tools/explainability.py`) — deterministic `Evidence Sufficiency Score` (*internal heuristic, not a calibrated probability*) paired with bilingual rationale factors and auditable step trace.
- **Day-1 CSV Shift Intake** (`src/tools/csv_shift_intake.py`) — accepts `1–500` shift rows (`≤ 1 MB`) with flexible column aliases and prompt-injection scanning. *Diagnostic scope depends on data completeness, reference conditions, and sensor availability; insufficient evidence triggers explicit abstention.*
- **Gross vs. Net Savings-Recovery Sensitivity** (`src/tools/roi_scenarios.py`) — models `0–100%` hypothetical recovery scenarios against the proposed `$12,000/yr` base SaaS subscription (`USD` / `AED`).

### 3. Seven Championship Modules
| Module | File | Function |
| :--- | :--- | :--- |
| **Forecasting** | `src/tools/forecasting.py` | Multi-domain degradation trend projection |
| **Carbon & ESG** | `src/tools/carbon_esg.py` | Scope 2 energy-linked emissions impact modeling |
| **What-If Simulator** | `src/tools/what_if.py` | Trade-off modeling under human approval gates |
| **Virtual Soft Sensors** | `src/tools/soft_sensors.py` | Derived indicator estimation when optional sensors are absent |
| **Hash-Chain Audit** | `src/tools/audit_chain.py` | Canonical JSON **SHA-256 hash chain** tamper detection |
| **Marine Intake Guard** | `src/tools/marine_intake_guard.py` | Turbidity, pretreatment & cross-stage disturbance screening |
| **Abstention Certificate** | `src/tools/abstention_certificate.py` | Formal refusal artifact when evidence is insufficient |

### 4. Classic Lab Report (3-Page Bilingual Output)
- Routes: `/api/report/html?lang=en&currency=USD` and `/api/report/html?lang=ar&currency=AED`
- Page 1: Executive finding & 4-node Cross-Stage Root Cause Chain.
- Page 2: Hypothetical Gross vs. Net savings-recovery sensitivity (`USD` / `AED`).
- Page 3: Audit summary labeled **`SHA-256 HASH CHAIN VERIFIED`** (*tamper detection — not a public blockchain, and SHA-256 alone does not guarantee absolute immutability against full chain rewrite*).

---

## System Architecture

```mermaid
flowchart LR

    U((Operator / Engineer))
    DATA[(Shift CSV / Telemetry)]

    subgraph UX["Presentation Layer"]
        WEB["Vercel 5-Tab UI (EN/AR)"]
        ST["Streamlit Demo"]
    end

    subgraph SAFE["Safety Boundary"]
        GUARD["Prompt-Injection Guard"]
        PERM["Permission Policy"]
    end

    subgraph AGENT["Bounded Agent Loop"]
        PLAN["Plan / Select Tool"]
        ACT["Act (Approved Registry)"]
        OBS["Observe"]
        REF["Reflect"]
        DEC{"Evidence Sufficient?"}

        PLAN --> ACT
        ACT --> OBS
        OBS --> REF
        REF --> DEC
        DEC -- Continue --> PLAN
    end

    subgraph TOOLS["Deterministic Engineering Tools"]
        NORM["ASTM D4516-19a-Based Normalization"]
        MAR["Marine Intake & Cross-Stage Chain"]
        CSV["Day-1 CSV Screening"]
        EXP["Explainability & Abstention"]
        ROI["ROI / ESG / What-If / Forecast"]
        MCP["MCP Knowledge Retrieval"]
        MEM["SQLite Incident Memory"]
        REP["Classic Lab Report"]
    end

    LLM["Swappable LLM Layer (Gemini 3.5 Flash-Lite)"]
    AUDIT[("SHA-256 Audit Chain")]
    COST[("Cost Tracker")]

    U --> WEB
    U --> ST
    DATA --> WEB
    DATA --> ST

    WEB --> GUARD
    ST --> GUARD
    GUARD --> PERM
    PERM --> PLAN

    LLM -. "Tool selection & concise reasoning" .-> PLAN

    ACT --> NORM & MAR & CSV & EXP & ROI & MCP & MEM & REP
    NORM & MAR & CSV & EXP & ROI & MCP & MEM & REP --> OBS

    DEC -- Yes --> RESULT["Evidence-Grounded Report (Human Sign-Off)"]
    DEC -- No / Insufficient --> ABST["Abstention Certificate"]
    DEC -- Unsafe Input --> BLOCK["SAFETY_BLOCK"]
    DEC -- Limit Reached --> FAIL["MAX_TURNS_REACHED"]

    AGENT -.-> AUDIT
    AGENT -.-> COST
```

### LLM Governance & Model Swappability
- **Current Model:** `gemini-3.5-flash-lite` behind a **provider-agnostic abstraction** for straightforward replacement ahead of its announced retirement on/after **21 July 2027**.
- **Principle:** *The LLM selects approved diagnostic tools; deterministic Python code performs all numerical calculations.*
- **Cost Reference:** `$0.00062242 / task` average paid-tier reference cost (`$0.10` task budget cap). *Full multi-call/retry token breakdown and endpoint privacy audit remain tracked as pre-pilot checklist items.*

---

## Verification & Quality Status

> **Important Distinction:** Software unit tests verify deterministic code execution — **they are not claims of real-world field diagnostic accuracy.**

| Verification Gate | Verified Result |
| :--- | :--- |
| **Automated Test Suite (`pytest`)** | **822 / 822 passed** in `14.24s` (`checkpoint-822-100cov`) |
| **Source Code Coverage (`--cov=src`)** | **100.00%** (`4,526` statements · `0` missed · zero `# pragma: no cover`) |
| **Prompt-Injection Test Suite (Early)** | **24** malicious cases blocked · **6** benign cases passed (`0` false positives) |
| **Sensor-Health Checks** | **4** checks exercised in current test suite |
| **MCP SDK & Protocol Verification** | Official **`mcp==2.3.0`** verified end-to-end |
| **M8ven External Trust Index** | **Verified Publisher · Live Monitored · 2 Read-Only Tools Verified** |
| **Persistent Memory Restart Check** | SQLite recovery verified across independent Python processes |
| **Real-World Bug Fixed & Retested** | `KeyError: 'message'` (`NON_RECOVERABLE_ERROR`) in `normalization.py` |
| **PLC / SCADA Write Capability** | **None** (strictly read-only advisory prototype) |
| **Field Diagnostic Accuracy (FP/FN)** | *Pending independent multi-case real-plant benchmark* |

---

## MCP & External Trust Verification

AquaMind implements its MCP server and client with the official **Model Context Protocol Python SDK (`mcp==2.3.0`)** under `src/mcp_integration`.

AquaMindAI-Agent is listed on the **[M8ven Trust Index](https://m8ven.ai/mcp/xmohamedtariq/aquamindai-agent)** as a **Verified Publisher** and **Live Monitored** MCP project:
- **2 MCP tools verified** as strictly read-only (`readOnlyHint = true`, `destructiveHint = false`, `idempotentHint = true`, `openWorldHint = false`).
- Zero findings of credential exfiltration, sensitive-file access, or code obfuscation.

---

## Synthetic Benchmark Example (Intermediate Transparency)

Controlled synthetic benchmarks validate normalization and abstention behavior *(not real-plant incidents)*:

| Synthetic Scenario | Raw Δ | Normalized Δ | `wrong_cip_risk_detected` | `real_decline_detected` |
| :--- | :---: | :---: | :---: | :---: |
| `cooling_only_synthetic` | `-15.88%` | `0.00%` | `True` | `False` |
| `true_decline_synthetic` | `-28.50%` | `-15.00%` | `False` | `True` |

---

## Honest Scope, Standards & Validation Roadmap

- **Standards:** Uses **`ASTM D4516-19a-based normalization of supported RO performance parameters`** (*not* a claim of full ASTM certification for the entire system).
- **Day-1 CSV Boundary:** Enables preliminary screening using available measurements; missing or insufficient evidence triggers explicit **Abstention** rather than an unsupported diagnosis.
- **No Unvalidated Commercial Claims:** No paid customers or live field pilots exist yet. Initial validation follows a two-stage protocol:
  1. **Stage 1 — Initial CSV Review:** Blind review by an independent SWRO engineer on a single de-identified shift CSV (reporting agreement, disagreements, errors, and abstentions — not general accuracy).
  2. **Stage 2 — Multi-Case Benchmark:** Precision, recall, FP/FN rates, confidence calibration, and `P50/P95` latency once sufficient independent labeled cases are gathered.
- **Phase 2 Vision — Greenfield RO Design Copilot:** *Post-validation expansion to help prospective buyers evaluate water-quality lab tests, target output, and preliminary CapEx/OpEx trade-offs alongside specialist hydraulic tools (e.g., WAVE, DS2, IMSDesign).*

---

## Key Reviewer Evidence

| Evidence | Link |
| :--- | :--- |
| Agent goal, tools, limits & permissions | [agent_spec.md](./agent_spec.md) |
| Successful real-Gemini execution trace | [traces/success_1.jsonl](./traces/success_1.jsonl) |
| Near-failure data-quality recovery trace | [traces/near_failure_recovery.jsonl](./traces/near_failure_recovery.jsonl) |
| Safety-block trace (`SAFETY_BLOCK`) | [traces/explicit_failure.jsonl](./traces/explicit_failure.jsonl) |
| Live task-failure trace (`MAX_TURNS_REACHED`) | [traces/max_turns_failure.jsonl](./traces/max_turns_failure.jsonl) |
| Cost methodology & budgeting notes | [cost_analysis.md](./cost_analysis.md) |
| Diagnostic quality evaluation | [evidence/diagnostic_quality_evaluation.txt](./evidence/diagnostic_quality_evaluation.txt) |
| End-to-end scenario evaluation | [evidence/diagnostic_scenario_evaluation.txt](./evidence/diagnostic_scenario_evaluation.txt) |
| MCP SDK resolution & end-to-end checks | [evidence/mcp_runtime_resolution.txt](./evidence/mcp_runtime_resolution.txt) · [evidence/mcp_protocol_end_to_end.txt](./evidence/mcp_protocol_end_to_end.txt) |
| Memory restart & permission checks | [evidence/memory_restart_verify.txt](./evidence/memory_restart_verify.txt) · [evidence/permission_layer.txt](./evidence/permission_layer.txt) |
| Prompt-injection & hostile-input tests | [evidence/prompt_injection_safety.txt](./evidence/prompt_injection_safety.txt) · [evidence/hostile_inputs_test.txt](./evidence/hostile_inputs_test.txt) |
| Demo walkthrough guide | [DEMO.md](./DEMO.md) |

---

## Repository Structure

```text
AquaMindAI-Agent/
├── src/
│   ├── agent/                # Planning, state, reflector, bounded runtime loop
│   ├── audit/                # Append-only audit logging
│   ├── cost/                 # Token, cost & budget tracking
│   ├── knowledge/            # Source-grounded diagnostic knowledge services
│   ├── llm/                  # Swappable LLM layer (Gemini reasoner)
│   ├── mcp_integration/      # Official MCP (2.3.0) server & client
│   ├── memory/               # Persistent SQLite incident memory
│   ├── safety/               # Prompt-injection guard & permissions
│   ├── tools/                # Engineering, championship & competitive-edge modules
│   └── tracing/              # Audit-safe JSONL execution tracing
├── frontend/                 # 50/50 split entry & 5-tab bilingual Vercel UI
├── tests/                    # 822 automated tests (100.00% src coverage)
├── data/                     # Controlled synthetic RO datasets
├── knowledge/                # Curated engineering reference knowledge
├── traces/                   # Success, recovery, safety & MAX_TURNS traces
├── evidence/                 # Verification logs & reviewer evidence
├── scripts/                  # Reproducible trace & evaluation utilities
├── web_app.py                # FastAPI / Vercel production backend
├── streamlit_app.py          # Interactive Streamlit application
├── agent_spec.md             # Formal agent specification
├── cost_analysis.md          # Token & cost methodology
├── DEMO.md                   # Guided demo walkthrough
└── LICENSE                   # MIT License
```

---

## Reproduce Verification Locally

```bash
git clone [https://github.com/xmohamedtariq/AquaMindAI-Agent.git](https://github.com/xmohamedtariq/AquaMindAI-Agent.git)
cd AquaMindAI-Agent
python -m venv .venv
```

**Windows PowerShell:**
```powershell
& ".\.venv\Scripts\python.exe" -m pytest tests --cov=src --cov-report=term-missing --cov-fail-under=100
```

**Expected verified output:**
```text
TOTAL   4526   0   100%
822 passed
```

**Run with live Gemini reasoning enabled (never commit API keys):**
```powershell
$env:AQUAMIND_LLM_ENABLED="true"
$env:AQUAMIND_LLM_MODEL="gemini-3.5-flash-lite"
$env:AQUAMIND_TASK_BUDGET_USD="0.10"
$env:GEMINI_API_KEY="<your-secret-key>"
& ".\.venv\Scripts\python.exe" -m streamlit run streamlit_app.py
```

---

<div align="center">

**Built with precision for reliable desalination operations.**

`AQUAMIND AI AGENT` · `PERMEATE CREST` · `PURE PRECISION · نقاء دقيق`

Licensed under the [MIT License](./LICENSE).

</div>
