<div align="center">
  <img src="docs/assets/permeate-crest-mark.png" alt="Permeate Crest — AquaMindAI mark" width="176" />
  <h1>AquaMindAI-Agent</h1>
  <p><strong>PERMEATE CREST · PURE PRECISION</strong></p>
  <p><strong>The Read-Only Intelligence Layer for RO Operations</strong></p>
  <p>Transforming limited operational CSV data into explainable, auditable desalination diagnostics.</p>

  <p>
    <a href="https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/"><img src="https://img.shields.io/badge/Live_Web_Prototype-Open-0B7285?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Web Prototype" /></a>
    <a href="https://aquamindai-agent.onrender.com/"><img src="https://img.shields.io/badge/Interactive_Demo-Open-0B7285?style=for-the-badge&logo=streamlit&logoColor=white" alt="Interactive Demo" /></a>
    <a href="https://github.com/xmohamedtariq/AquaMindAI-Agent"><img src="https://img.shields.io/badge/GitHub-Repository-183B46?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Repository" /></a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.14" />
    <img src="https://img.shields.io/badge/FastAPI-Deployed_Prototype-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/MCP_SDK-2.3.0-183B46?style=flat-square" alt="MCP SDK 2.3.0" />
    <img src="https://img.shields.io/badge/ASTM-D4516--19a_Based-0B7285?style=flat-square" alt="ASTM D4516-19a based" />
    <img src="https://img.shields.io/badge/Tests-822%2F822_Passed-16856B?style=flat-square&logo=pytest&logoColor=white" alt="822 tests passed" />
    <img src="https://img.shields.io/badge/Source_Statement_Coverage-100%25-16856B?style=flat-square" alt="100 percent source statement coverage" />
    <img src="https://img.shields.io/badge/Mode-Read--Only_Advisory-C17A24?style=flat-square" alt="Read-only advisory" />
    <img src="https://img.shields.io/badge/License-MIT-52636A?style=flat-square" alt="MIT License" />
  </p>
  <p><sub>Dubai Chamber of Digital Economy · Create AI Agents Championship 2026–2027 · Best Business AI Agent</sub></p>
</div>

---

> **Project status:** Working, deployed prototype. External RO-plant validation is pending. Automated software tests do not establish real-world diagnostic accuracy or customer savings.

## Contents

- [Overview](#-overview)
- [Why AquaMindAI](#-why-aquamindai)
- [Live experiences](#-live-experiences)
- [How the agent works](#-how-the-agent-works)
- [Core capabilities](#-core-capabilities)
- [MCP and persistent memory](#-mcp-and-persistent-memory)
- [Safety and human oversight](#-safety-and-human-oversight)
- [Engineering verification](#-engineering-verification)
- [Synthetic diagnostic examples](#-synthetic-diagnostic-examples)
- [Current limitations and validation plan](#-current-limitations-and-validation-plan)
- [Quickstart](#-quickstart)
- [Configuration](#-configuration)
- [Reproduce the test suite](#-reproduce-the-test-suite)
- [Repository structure](#-repository-structure)
- [Evidence and technical references](#-evidence-and-technical-references)
- [Commercial hypothesis](#-commercial-hypothesis)
- [Creator](#-creator)

---

## 🌊 Overview

**AquaMindAI-Agent** is a bounded, read-only AI engineering assistant for reverse-osmosis (RO) desalination operations. It analyzes available operating data, runs deterministic engineering tools, retrieves approved knowledge, and produces traceable diagnostic outputs for human review.

The current prototype focuses on a specific operational question:

> **Do observed RO performance changes indicate genuine membrane deterioration, or could they be explained by changing feedwater conditions or upstream pretreatment disturbances?**

AquaMindAI is not a general-purpose chatbot and does not control desalination equipment.

### Operating principle

<div align="center">
  <h3>Model-assisted investigation · Deterministic calculations · Human decisions</h3>
  <p><strong>The agent selects from approved capabilities. Python tools perform numerical calculations. Engineers retain operational authority.</strong></p>
</div>

### At a glance

| Area | Current implementation |
|---|---|
| Product mode | Read-only advisory; no PLC/SCADA write path |
| Primary input | Shift-level CSV, 1–500 rows, up to 1 MB |
| Engineering workflow | Supported ASTM D4516-19a-based normalization and cross-stage diagnostics |
| Diagnostic chain | Intake → DMF/SDI → Cartridge ΔP → RO membranes |
| Agent controls | Approved tool registry, safety checks, execution traces, abstention |
| Knowledge interface | Model Context Protocol (MCP) |
| Persistent incident memory | SQLite, with permission-controlled writes |
| Outputs | Bilingual EN/AR Classic Lab Report and structured traces |
| Current maturity | Deployed prototype; external operational validation pending |

---

## 🧭 Why AquaMindAI

RO operators must interpret several interacting signals before deciding whether a performance change warrants further investigation. Feedwater temperature, intake turbidity, silt-density index (SDI), pretreatment condition, cartridge differential pressure, and membrane performance describe different parts of the process.

AquaMindAI is designed to bring those signals into one explainable preliminary screening workflow.

### The initial product wedge

- **Day-1 CSV screening:** Preliminary analysis from limited shift-level data, without first requiring a full 12-month seasonal dataset for supported use cases.
- **Cross-stage reasoning:** Connects marine intake and pretreatment indicators to downstream RO performance.
- **Evidence-aware output:** Makes missing or insufficient evidence visible and can abstain rather than force a diagnosis.
- **Operational reporting:** Produces bilingual reports intended to support engineering review and shift handover.
- **Read-only boundary:** Does not issue commands to plant control systems.

These are intended positioning advantages. Diagnostic superiority over established RO analytics platforms has not yet been demonstrated through an authorized head-to-head field benchmark.

---

## 🚀 Live experiences

| Experience | What it provides | Link |
|---|---|---|
| **Web prototype** | Product-oriented interface, five-tab workspace, EN/AR and USD/AED switching, report export, and Judge Demo entry | [Open web prototype](https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/) |
| **Interactive agent demo** | Step-by-step investigation workflow for technical inspection | [Open Streamlit demo](https://aquamindai-agent.onrender.com/) |
| **Project showcase** | Visual project overview | [Open showcase](https://xmohamedtariq.github.io/AquaMindAI-Agent-Showcase/) |
| **Agent specification** | Tool boundaries, permissions, and agent behavior | [Read agent specification](agent_spec.md) |
| **Guided demo** | Suggested investigation walkthrough | [Read demo guide](DEMO.md) |

### The five-tab workspace

| Tab | Main functions |
|---|---|
| **1. Operations & Diagnosis** | KPI overview, scenario presets, Evidence Sufficiency Score (internal heuristic), execution trace, raw-versus-normalized chart, and CSV intake |
| **2. Marine Intake & Sensors** | Intake and pretreatment parameters, cross-stage root-cause chain, sensor-health checks, and derived soft-sensor indicators |
| **3. Forecast & What-If** | Trend projections and scenario exploration with human-approval gates |
| **4. ROI & Carbon ESG** | Gross-versus-net savings sensitivity and energy-linked Scope 2 emissions estimates |
| **5. Audit & Safety** | Hash-chain verification, abstention artifact, and safety-test telemetry |

### Suggested first evaluation

1. Open the [interactive Streamlit demo](https://aquamindai-agent.onrender.com/).
2. Select the available demo dataset under the data-source controls.
3. Run the investigation and inspect the investigation summary.
4. Review the selected tools, observations, termination status, and generated report.

Use synthetic examples for demonstrations unless real plant data has been approved for the specific processing environment.

---

## 🧠 How the agent works

AquaMindAI combines a bounded agent workflow with an approved tool registry and deterministic engineering functions. Model-assisted reasoning is constrained by the available actions, permissions, task budget, and runtime limits.

```mermaid
flowchart TD
    A[Engineer / Operator] --> B[CSV Upload or API Input]
    B --> C[Input Validation and Safety Guard]
    C --> D[Sensor Health and Data Quality]
    D --> E[Bounded Agent Orchestrator]
    E --> F[Approved Diagnostic Tool Registry]
    F --> G[Deterministic Engineering Calculations]
    G --> H[Observe Results and Check Evidence]
    H --> I{Evidence sufficient?}
    I -- Yes --> J[Explainable Diagnostic Report]
    I -- No --> K[Abstention Certificate]
    I -- Unsafe --> L[Safety Block]
    J --> M[SHA-256 Audit Chain]
    K --> M
    L --> M
    M --> N[Human Engineer Review]
    N --> O[Human-Owned Operational Decision]
    O -. No automated actuation .-> P[PLC / SCADA: No Write Path]
```

### Investigation sequence

1. **Validate:** Check file structure, supported fields, and input safety.
2. **Assess:** Screen sensor health and data quality.
3. **Normalize:** Apply supported ASTM D4516-19a-based normalization calculations.
4. **Diagnose:** Evaluate available intake, pretreatment, cartridge, and membrane indicators.
5. **Assess evidence:** Produce an internal Evidence Sufficiency Score and determine whether the available evidence supports an output.
6. **Record:** Write execution and audit events to the configured trace and hash-chain mechanisms.
7. **Report:** Generate a structured bilingual report or an explicit abstention artifact.
8. **Review:** A qualified human reviews the findings; plant decisions remain outside the agent's authority.

The Evidence Sufficiency Score is an internal heuristic, not a statistically calibrated probability of diagnostic correctness.

---

## ✨ Core capabilities

| Capability | Module | Purpose |
|---|---|---|
| **Marine-to-Membrane diagnosis** | `marine_intake_guard.py` | Relates turbidity and optional SDI, DMF service/backwash, and cartridge ΔP indicators to downstream RO performance |
| **RO normalization** | `normalization.py` | Applies ASTM D4516-19a-based normalization to supported RO performance parameters |
| **CSV shift intake** | `csv_shift_intake.py` | Accepts 1–500 rows (≤1 MB), supports column aliases, and screens input content |
| **Evidence and explainability** | `explainability.py` | Produces an internal evidence-sufficiency heuristic and execution trace |
| **Abstention** | `abstention_certificate.py` | Generates a formal artifact when available evidence is missing or insufficient |
| **ROI sensitivity** | `roi_scenarios.py` | Models gross-versus-net savings scenarios; outputs are hypothetical, not verified customer savings |
| **Forecasting** | `forecasting.py` | Projects trends within the limits of available input data |
| **What-if analysis** | `what_if.py` | Explores operational trade-offs with human-approval boundaries |
| **Soft sensors** | `soft_sensors.py` | Estimates derived indicators when supported inputs are available; estimates are not physical sensor readings |
| **Carbon / ESG** | `carbon_esg.py` | Models energy-linked Scope 2 emissions impacts |
| **Audit chain** | `audit_chain.py` | Uses canonical JSON and SHA-256 hash chaining to detect changes to recorded entries |
| **Lab report** | `lab_report.py` | Generates a three-page EN/AR report with diagnostic context and a human sign-off area |

### Engineering boundary

ASTM D4516-19a-based normalization applies only to supported parameters and implemented calculations. This is **not** a claim that the complete AquaMindAI system is ASTM-certified or endorsed by ASTM International.

---

## 🔌 MCP and persistent memory

AquaMindAI integrates the official **Model Context Protocol Python SDK (`mcp==2.3.0`)** through its MCP server/client implementation.

The MCP layer exposes curated engineering knowledge through controlled tools and resources. The current project evidence records end-to-end protocol checks, including client/server connection, tool discovery, knowledge search, and resource access.

### External MCP listing

AquaMindAI-Agent is listed in the [M8ven Trust Index](https://m8ven.ai/mcp/xmohamedtariq/aquamindai-agent). The listing reports publisher verification and monitoring status, and identifies two MCP tools as read-only under their declared behavior hints.

This listing is an external repository/tool review. It is **not** a formal security certification, independent penetration test, or proof of field safety. Refer to the live listing for its current scan date and scope.

### Persistent incident memory

SQLite is used for persistent incident memory. Writes are permission-controlled rather than automatically granted to the agent planner. The verification materials include recovery checks across separate Python processes.

---

## 🛡️ Safety and human oversight

Safety is enforced through architecture and permissions, not only through prompt instructions.

| Control | Current boundary |
|---|---|
| Physical control | No PLC/SCADA write capability in the current prototype |
| Tool execution | Restricted to the approved tool registry |
| Prompt injection | Early malicious/benign test suite; not independent penetration testing |
| Human approval | Required for high-impact or approval-gated actions and What-If workflows |
| Abstention | Explicit output when evidence is insufficient |
| Auditability | Execution traces and canonical JSON SHA-256 hash-chain verification |
| Persistent writes | Permission-controlled |

### Important integrity limitations

- A SHA-256 hash chain can help detect changes to recorded entries. It does not, by itself, prevent an attacker from rebuilding an entire chain or provide independent trusted timestamping.
- Soft-sensor values are derived estimates and must not be represented as direct physical measurements.
- A read-only plant-control boundary does not automatically secure uploaded operational data or third-party API processing.
- Before any real plant data is uploaded, verify the exact Google API product and endpoint, billing tier, request/response logging settings, abuse-monitoring terms, processing region, and applicable retention/deletion controls.
- Do not upload confidential plant records unless the data owner has approved the processing arrangement.

---

## ✅ Engineering verification

The following table is a **verification snapshot** from the documented test run. It describes software checks, not field diagnostic performance.

| Verification gate | Recorded result | Interpretation |
|---|---:|---|
| Automated pytest suite | **822 / 822 passed** | Automated tests passed in the recorded run |
| Source statement coverage | **100.00%** | 4,526 measured statements in `src/`; this is statement coverage, not branch coverage |
| Prompt-injection suite | **24 malicious blocked** | Early test suite; not independent penetration testing |
| Benign input checks | **6 passed; 0 false positives** | Limited to the recorded benign test set |
| Sensor-health checks | **4 exercised** | Exercised within the automated suite |
| MCP protocol | **End-to-end check passed** | Client/server and resource/tool verification recorded |
| SQLite persistence | **Verified across restarts** | Stored incident recovered in an independent process check |
| Bug regression | **Fixed and retested** | `KeyError: 'message'` in `normalization.py` |
| PLC / SCADA write path | **None** | Read-only advisory prototype |
| Field diagnostic accuracy | **Pending** | Requires independent labeled real-plant cases |
| Latency and API recovery | **Pending benchmark** | P50/P95 and recovery measurements not yet reported |

**Recorded test snapshot:** `822 passed in 14.24s` · tag: `checkpoint-822-100cov`.

### Controlled synthetic examples

| Scenario | Raw performance change | Normalized change | Wrong-CIP risk detected | Real decline detected |
|---|---:|---:|---|---|
| `cooling_only_synthetic` | −15.88% | 0.00% | `true` | `false` |
| `true_decline_synthetic` | −28.50% | −15.00% | `false` | `true` |

These are controlled synthetic examples that demonstrate expected software behavior. They are not independently validated plant cases and do not establish field accuracy.

---

## ⚠️ Current limitations and validation plan

AquaMindAI is a working prototype awaiting external operational validation.

### Not yet established

- Diagnostic agreement, precision, recall, false-positive rate, and false-negative rate on independent real-plant data.
- Verified customer savings or avoided CIP events.
- Willingness to pay or paid customer demand at the proposed price.
- Statistically calibrated confidence probabilities.
- Full end-to-end LLM cost per completed task, including all model calls and retries.
- Production-grade enterprise security, RBAC/SSO, and formal retention controls.
- P50/P95 latency and concurrent-load capacity.

### Two-stage validation plan

**Stage 1 — Initial blind CSV review**

An independent SWRO process engineer reviews one de-identified operational CSV and records expected findings before seeing AquaMindAI's output. The review records agreements, disagreements, errors, and abstentions across supported diagnostic areas. A single file is not used to claim general accuracy or a field-validated product.

**Stage 2 — Multi-case benchmark**

After a sufficient number of independent labeled cases are available, evaluate precision, recall, false positives, false negatives, abstention quality, confidence calibration, and P50/P95 latency.

### Future direction — outside the current MVP

A potential Greenfield RO Design Copilot may be explored after operational validation. It could help prospective buyers review water-quality reports, target output, and preliminary CapEx/OpEx trade-offs alongside specialist design tools. This is a future vision, not a current AquaMindAI capability.

---

## 💻 Quickstart

### Requirements

- Python 3.14 (as used in the recorded verification environment)
- Git
- A Gemini API key only if live model-assisted reasoning is enabled

### 1. Clone the repository

```bash
git clone https://github.com/xmohamedtariq/AquaMindAI-Agent.git
cd AquaMindAI-Agent
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure live Gemini reasoning (optional)

**Windows PowerShell**

```powershell
$env:AQUAMIND_LLM_ENABLED = "true"
$env:AQUAMIND_LLM_MODEL = "gemini-3.5-flash-lite"
$env:AQUAMIND_TASK_BUDGET_USD = "0.10"
$env:GEMINI_API_KEY = "<your-secret-key>"
```

Never commit API keys, credentials, customer CSVs, or private traces to the repository.

### 5. Run the interactive demo

```bash
python -m streamlit run streamlit_app.py
```

For the deployed web experience, use the [Vercel web prototype](https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/).

---

## 🧪 Reproduce the test suite

Run the full test suite with the documented source statement-coverage gate:

```powershell
python -m pytest tests --cov=src --cov-report=term-missing --cov-fail-under=100
```

The recorded verification snapshot is:

```text
822 passed in 14.24s
TOTAL    4526    0    100%
```

Results can change with code, dependencies, Python version, environment variables, and external service availability. Re-run the command against the commit you intend to submit rather than relying only on this README snapshot.

---

## 🗂️ Repository structure

```text
AquaMindAI-Agent/
├── docs/
│   └── assets/
│       └── permeate-crest-mark.png
├── frontend/                  # Web interface
├── src/
│   ├── agent/                 # Agent runtime and orchestration
│   ├── audit/                 # Audit logging
│   ├── cost/                  # Token, cost, and budget tracking
│   ├── knowledge/             # Curated engineering knowledge
│   ├── llm/                   # Provider/model integration layer
│   ├── mcp_integration/       # MCP server and client
│   ├── memory/                # SQLite incident memory
│   ├── safety/                # Prompt-injection guard and permissions
│   ├── tools/                 # Engineering, diagnostic, and reporting tools
│   └── tracing/               # Structured execution traces
├── tests/                     # Automated tests
├── data/                      # Controlled datasets
├── knowledge/                 # Curated references
├── traces/                    # Reproducible JSONL traces
├── evidence/                  # Verification output and evaluation evidence
├── scripts/                   # Utility and evaluation scripts
├── web_app.py                 # FastAPI entry point
├── streamlit_app.py           # Streamlit entry point
├── agent_spec.md              # Agent behavior and permissions
├── cost_analysis.md           # Cost methodology
├── DEMO.md                    # Demo walkthrough
├── requirements.txt
└── LICENSE
```

---

## 📚 Evidence and technical references

The repository includes supporting artifacts for reviewers who want to inspect implementation and test evidence.

| Evidence | File |
|---|---|
| Agent behavior, tools, limits, and permissions | [`agent_spec.md`](agent_spec.md) |
| Successful live-model execution trace | [`traces/success_1.jsonl`](traces/success_1.jsonl) |
| Near-failure data-quality recovery | [`traces/near_failure_recovery.jsonl`](traces/near_failure_recovery.jsonl) |
| Safety-block trace | [`traces/explicit_failure.jsonl`](traces/explicit_failure.jsonl) |
| Runtime-limit failure trace | [`traces/max_turns_failure.jsonl`](traces/max_turns_failure.jsonl) |
| Cost and token methodology | [`cost_analysis.md`](cost_analysis.md) |
| Diagnostic quality evaluation | [`evidence/diagnostic_quality_evaluation.txt`](evidence/diagnostic_quality_evaluation.txt) |
| Diagnostic scenario evaluation | [`evidence/diagnostic_scenario_evaluation.txt`](evidence/diagnostic_scenario_evaluation.txt) |
| MCP runtime resolution | [`evidence/mcp_runtime_resolution.txt`](evidence/mcp_runtime_resolution.txt) |
| MCP protocol end-to-end verification | [`evidence/mcp_protocol_end_to_end.txt`](evidence/mcp_protocol_end_to_end.txt) |
| Prompt-injection safety checks | [`evidence/prompt_injection_safety.txt`](evidence/prompt_injection_safety.txt) |
| Permission-layer verification | [`evidence/permission_layer.txt`](evidence/permission_layer.txt) |
| Memory restart verification | [`evidence/memory_restart_verify.txt`](evidence/memory_restart_verify.txt) |
| Guided demo walkthrough | [`DEMO.md`](DEMO.md) |

---

## 💼 Commercial hypothesis

AquaMindAI's initial commercial hypothesis is a proposed **$12,000 per licensed plant deployment per year**, subject to site-specific operational economics and buyer validation.

- **Target users:** RO operators, shift supervisors, process engineers, and lab technicians.
- **Potential buying accounts:** Plant owners and regional O&M contractors that may license multiple deployments.
- **Initial target segment:** Mid-sized SWRO plants in the 3,000–20,000 m³/day range, initially focusing on the UAE and Saudi Arabia.
- **Current commercial status:** No paid customers or live field pilots have been claimed in this project snapshot. Price acceptance, CAC, LTV, churn, and human service costs remain unvalidated.

The price is a hypothesis, not an established market rate. A plant should be qualified on its own operational economics; capacity alone does not establish ROI.

---

## 👨‍💻 Creator

**Mohammed Tariq** · [@xmohamedtariq](https://github.com/xmohamedtariq)<br>
Builder & Lead Developer — AquaMindAI-Agent

Focused on designing safe, deterministic, and evidence-grounded AI agent systems for industrial and operational workflows, combining bounded model reasoning, MCP tool orchestration, reproducible testing, and human-in-the-loop product design.

- [GitHub](https://github.com/xmohamedtariq)
- [AquaMindAI live prototype](https://aquamindai-agent-git-main-mohammed-tariq1.vercel.app/)
- [AquaMindAI interactive demo](https://aquamindai-agent.onrender.com/)
- [M8ven Trust Index listing](https://m8ven.ai/mcp/xmohamedtariq/aquamindai-agent)

---

<div align="center">
  <strong>AQUAMINDAI-AGENT · PERMEATE CREST · PURE PRECISION</strong>
  <br />
  <sub>Built with engineering discipline for explainable reverse-osmosis operations.</sub>
  <br />
  <sub>MIT License · Read-only advisory prototype · Field validation pending</sub>
</div>
