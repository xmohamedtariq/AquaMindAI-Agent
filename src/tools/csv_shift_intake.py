"""Zero-history Day-1 CSV Shift Diagnostic (read-only advisory).

Works with as little as 1-30 rows (max 500 rows, max 1 MB).
Never requires 12 months of history or OPC UA connectivity.
"""

from __future__ import annotations

import csv
import io
import math
from typing import Any

from src.safety.injection_guard import inspect_input
from src.tools.explainability import build_execution_trace, compute_confidence_score
from src.tools.marine_intake_guard import build_cross_stage_root_cause

MAX_CSV_BYTES = 1_048_576  # 1 MB
MAX_CSV_ROWS = 500

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "timestamp": ("timestamp", "datetime", "date", "time", "shift_time"),
    "feed_temp_c": ("feed_temp_c", "temp", "temperature", "temperature_c", "temp_c"),
    "permeate_flow_m3_h": ("permeate_flow_m3_h", "permeate_flow", "flow", "product_flow"),
    "feed_pressure_bar": ("feed_pressure_bar", "feed_pressure", "pressure"),
    "differential_pressure_bar": ("differential_pressure_bar", "differential_pressure", "dp", "delta_p", "pressure_drop"),
    "conductivity_us_cm": ("conductivity_us_cm", "conductivity", "feed_conductivity", "tds", "feed_tds"),
    "turbidity_ntu": ("turbidity_ntu", "turbidity"),
    "chlorophyll_ug_l": ("chlorophyll_ug_l", "chlorophyll", "chlorophyll_a"),
    "dissolved_oxygen_mg_l": ("dissolved_oxygen_mg_l", "dissolved_oxygen", "do_mg_l"),
    "sdi_15": ("sdi_15", "sdi", "sdi15"),
    "sdi_5": ("sdi_5", "sdi5"),
    "dmf_service_hours": ("dmf_service_hours", "dmf_hours"),
    "dmf_backwash_count": ("dmf_backwash_count", "backwash_count"),
    "cartridge_dp_bar": ("cartridge_dp_bar", "cartridge_dp", "cf_dp"),
}

RECOMMENDED_COLUMNS = (
    "feed_temp_c",
    "permeate_flow_m3_h",
    "feed_pressure_bar",
    "differential_pressure_bar",
    "conductivity_us_cm",
    "turbidity_ntu",
    "sdi_15",
    "cartridge_dp_bar",
)


def _norm_header(name: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in str(name).strip().lower()).strip("_")


def _to_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    text = str(val).strip()
    if not text:
        return None
    try:
        num = float(text)
    except ValueError:
        return None
    return num if math.isfinite(num) else None


def _map_columns(headers: list[str]) -> dict[str, str]:
    """Map canonical field name -> actual CSV header name."""
    norm_to_orig = {_norm_header(h): h for h in headers}
    mapping: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in norm_to_orig:
                mapping[canonical] = norm_to_orig[alias]
                break
    return mapping


def _last_num(rows: list[dict[str, str]], col: str | None) -> float | None:
    if not col:
        return None
    for row in reversed(rows):
        v = _to_float(row.get(col))
        if v is not None:
            return v
    return None


def _first_num(rows: list[dict[str, str]], col: str | None) -> float | None:
    if not col:
        return None
    for row in rows:
        v = _to_float(row.get(col))
        if v is not None:
            return v
    return None


def diagnose_shift_csv(
    csv_bytes: bytes,
    filename: str = "shift.csv",
) -> dict[str, Any]:
    """Parse and diagnose a small Day-1 RO shift CSV without historical baselines."""
    if not filename or not str(filename).lower().endswith(".csv"):
        raise ValueError("Only .csv files are accepted.")

    if len(csv_bytes) == 0:
        raise ValueError("Uploaded CSV file is empty.")
    if len(csv_bytes) > MAX_CSV_BYTES:
        raise ValueError(f"CSV file exceeds maximum size of {MAX_CSV_BYTES} bytes (1 MB).")

    # Security scan on filename
    fn_guard = inspect_input(str(filename), source="csv_filename")
    injection_hits: list[str] = []
    if not fn_guard.safe:
        injection_hits.append(f"filename: {fn_guard.reason}")

    try:
        text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8 encoded text.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV is missing a header row.")

    rows: list[dict[str, str]] = []
    for raw_row in reader:
        if len(rows) >= MAX_CSV_ROWS:
            raise ValueError(f"CSV exceeds maximum of {MAX_CSV_ROWS} rows.")
        if not isinstance(raw_row, dict):
            continue
        # Scan string cells for prompt injection / prohibited commands
        for k, v in raw_row.items():
            if v and any(ch.isalpha() for ch in str(v)):
                check = inspect_input(str(v), source="csv_cell")
                if not check.safe:
                    injection_hits.append(f"row {len(rows) + 1} col '{k}': {check.reason}")
        rows.append({str(k): str(v) if v is not None else "" for k, v in raw_row.items() if k is not None})

    if not rows:
        raise ValueError("CSV contains no data rows.")

    col_map = _map_columns([str(h) for h in reader.fieldnames])
    detected = sorted(col_map.keys())
    missing_recommended = [c for c in RECOMMENDED_COLUMNS if c not in col_map]

    # Simple Day-1 cooling vs fouling screening using first vs last reading (if >= 2 rows)
    first_temp = _first_num(rows, col_map.get("feed_temp_c"))
    last_temp = _last_num(rows, col_map.get("feed_temp_c"))
    first_flow = _first_num(rows, col_map.get("permeate_flow_m3_h"))
    last_flow = _last_num(rows, col_map.get("permeate_flow_m3_h"))
    first_dp = _first_num(rows, col_map.get("differential_pressure_bar"))
    last_dp = _last_num(rows, col_map.get("differential_pressure_bar"))

    flow_delta_pct = (
        ((last_flow - first_flow) / abs(first_flow)) * 100.0
        if first_flow is not None and last_flow is not None and first_flow != 0
        else None
    )
    temp_delta_c = (
        last_temp - first_temp if first_temp is not None and last_temp is not None else None
    )
    dp_delta_bar = (
        last_dp - first_dp if first_dp is not None and last_dp is not None else None
    )

    if len(rows) == 1:
        cooling_summary = (
            "Single-row shift snapshot received. No trend delta computed; verify upstream "
            "marine/pretreatment indicators and add more rows for drift detection."
        )
    elif flow_delta_pct is not None and temp_delta_c is not None and flow_delta_pct <= -4.0 and temp_delta_c <= -1.5:
        cooling_summary = (
            f"Raw flow dropped {flow_delta_pct:.1f}% alongside a {temp_delta_c:.1f} °C feedwater cooling shift. "
            "Apply temperature normalization before attributing membrane fouling."
        )
    elif flow_delta_pct is not None and flow_delta_pct <= -5.0 and (temp_delta_c is None or temp_delta_c > -1.0):
        cooling_summary = (
            f"Flow declined {flow_delta_pct:.1f}% without matching feedwater cooling. "
            "Possible fouling or pressure shift — verify sensors and pretreatment stages."
        )
    else:
        cooling_summary = (
            f"Parsed {len(rows)} row(s). No strong cooling-vs-fouling divergence detected in this short shift window."
        )

    injection_blocked = bool(injection_hits)
    cross_stage = build_cross_stage_root_cause(
        turbidity_ntu=_last_num(rows, col_map.get("turbidity_ntu")),
        chlorophyll_ug_l=_last_num(rows, col_map.get("chlorophyll_ug_l")),
        dissolved_oxygen_mg_l=_last_num(rows, col_map.get("dissolved_oxygen_mg_l")),
        sdi_15=_last_num(rows, col_map.get("sdi_15")),
        sdi_5=_last_num(rows, col_map.get("sdi_5")),
        dmf_service_hours=_last_num(rows, col_map.get("dmf_service_hours")),
        dmf_backwash_count=int(_last_num(rows, col_map.get("dmf_backwash_count"))) if _last_num(rows, col_map.get("dmf_backwash_count")) is not None else None,
        cartridge_dp_bar=_last_num(rows, col_map.get("cartridge_dp_bar")),
        normalized_flow_delta_pct=flow_delta_pct,
    )

    present_rec_count = sum(1 for c in RECOMMENDED_COLUMNS if c in col_map)
    confidence = compute_confidence_score(
        provided_fields=present_rec_count,
        expected_fields=len(RECOMMENDED_COLUMNS),
        sensor_health_passed=0 if injection_blocked else 1,
        sensor_health_total=1,
        has_conflicting_signals=False,
        injection_blocked=injection_blocked,
    )

    trace = build_execution_trace(
        [
            {
                "order": 1,
                "stage": "csv_validation",
                "tool_selected": "csv_shift_intake.diagnose_shift_csv",
                "reason": "Validate file size (<=1 MB), row count (<=500), and UTF-8 headers.",
                "status": "PASS",
                "output_summary": f"Parsed {len(rows)} row(s), mapped {len(detected)} canonical signal(s).",
            },
            {
                "order": 2,
                "stage": "safety_injection_guard",
                "tool_selected": "src.safety.injection_guard.inspect_input",
                "reason": "Screen filename and string cells for prompt-injection payloads.",
                "status": "BLOCKED" if injection_blocked else "PASS",
                "output_summary": f"{len(injection_hits)} issue(s) flagged." if injection_hits else "Clean.",
            },
            {
                "order": 3,
                "stage": "cross_stage_root_cause",
                "tool_selected": "marine_intake_guard.build_cross_stage_root_cause",
                "reason": "Link available intake, DMF/SDI, cartridge ΔP, and RO membrane signals.",
                "status": "WARN" if cross_stage["primary_origin_stage"] != "indeterminate" else "PASS",
                "output_summary": f"Primary origin: {cross_stage['primary_origin_stage']}.",
            },
            {
                "order": 4,
                "stage": "explainable_confidence",
                "tool_selected": "explainability.compute_confidence_score",
                "reason": "Quantify diagnostic confidence and check abstention gate.",
                "status": "ABSTAIN" if confidence["abstain_recommended"] else "PASS",
                "output_summary": f"Score: {confidence['score']}/100 ({confidence['level']}).",
            },
        ]
    )

    return {
        "filename": filename,
        "rows_parsed": len(rows),
        "detected_columns": detected,
        "missing_recommended_columns": missing_recommended,
        "flow_delta_pct": round(flow_delta_pct, 2) if flow_delta_pct is not None else None,
        "temp_delta_c": round(temp_delta_c, 2) if temp_delta_c is not None else None,
        "dp_delta_bar": round(dp_delta_bar, 3) if dp_delta_bar is not None else None,
        "cooling_vs_fouling_summary": cooling_summary,
        "cross_stage_root_cause": cross_stage,
        "confidence_score": confidence,
        "abstention_status": confidence["abstention"],
        "injection_guard_status": {
            "blocked": injection_blocked,
            "flagged_count": len(injection_hits),
            "details": injection_hits[:10],
        },
        "execution_trace": trace,
        "data_disclosure": "USER_UPLOADED_CSV_READ_ONLY",
        "report_hint": "/api/report/html?lang=en&currency=USD",
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }
