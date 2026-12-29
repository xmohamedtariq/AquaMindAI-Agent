"""Safety abstention gating and SHA-256 signed abstention certificates.

Implements 7 explicit abstention conditions with structured engineering rationale:
1. missing_critical_measurements
2. physically_invalid_data
3. unhealthy_essential_sensors
4. conflicting_evidence
5. insufficient_history
6. out_of_scope_case
7. missing_engineering_parameters
"""

from __future__ import annotations

import hashlib
from typing import Any

from src.tools.audit_chain import GENESIS_HASH, build_audit_entry

ABSTENTION_REASON_SPECS: dict[str, dict[str, str]] = {
    "missing_critical_measurements": {
        "why": "One or more critical RO operational measurements are missing.",
        "needed": "Permeate flow, feed pressure, differential pressure (ΔP), temperature, and feed TDS/conductivity.",
        "next": "Verify historian/CSV export mapping and supply missing mandatory columns.",
    },
    "physically_invalid_data": {
        "why": "Records contain physically impossible or non-finite values (e.g., negative ΔP, NaN/Inf, permeate > feed flow).",
        "needed": "Validated, finite measurements passing physical mass-balance and sign checks.",
        "next": "Inspect transmitter calibration, units, and raw historian tags before rerunning.",
    },
    "unhealthy_essential_sensors": {
        "why": "Essential instrumentation failed plausibility or flatline screening.",
        "needed": "Healthy, live readings from flow, pressure, ΔP, and conductivity transmitters.",
        "next": "Perform field gauge cross-check and clear frozen/stale sensor tags.",
    },
    "conflicting_evidence": {
        "why": "Available operational signals contradict each other across stages or metrics.",
        "needed": "Corroborating upstream pretreatment logs (SDI 15, turbidity, cartridge ΔP) and normalized metrics.",
        "next": "Reconcile lab grab samples against online analyzers with a process engineer.",
    },
    "insufficient_history": {
        "why": "Insufficient temporal window to support progressive trend, drift, or fouling claims.",
        "needed": "Chronologically ordered multi-row time series spanning a stable baseline and operating window.",
        "next": "Treat current output as a snapshot only and collect additional shift records.",
    },
    "out_of_scope_case": {
        "why": "Case falls outside the validated RO diagnostic scope (e.g., unsupported configuration or safety block).",
        "needed": "Domain-approved engineering review for non-standard membrane/process configurations.",
        "next": "Escalate to senior process engineering before making operational decisions.",
    },
    "missing_engineering_parameters": {
        "why": "Required engineering reference parameters (e.g., reference conditions or design limits) are absent.",
        "needed": "Baseline temperature, feed TDS, reference NDP, and unit specification.",
        "next": "Complete plant design baseline in Plant Intelligence before requesting normalization.",
    },
}


def should_abstain(
    sensor_health: dict[str, Any] | None = None,
    safety_blocked: bool = False,
    confidence_score: float | None = None,
    min_confidence: float = 0.65,
    *,
    missing_critical_fields: list[str] | None = None,
    has_invalid_data: bool = False,
    conflicting_evidence: bool = False,
    insufficient_history: bool = False,
    out_of_scope: bool = False,
    missing_engineering_params: list[str] | None = None,
) -> dict[str, Any]:
    """Determine whether AquaMind must abstain and escalate to human review."""
    reasons: list[str] = []
    evidence_gaps: list[str] = []
    needed: list[str] = []
    next_steps: list[str] = []

    def _add(code: str, detail: str) -> None:
        if code not in reasons:
            reasons.append(code)
        spec = ABSTENTION_REASON_SPECS.get(code)
        if spec:
            needed.append(spec["needed"])
            next_steps.append(spec["next"])
        evidence_gaps.append(detail)

    if safety_blocked:
        _add("safety_policy_blocked" if not out_of_scope else "out_of_scope_case", "Safety policy blocked untrusted input.")
    if out_of_scope:
        _add("out_of_scope_case", "Case marked outside validated RO diagnostic scope.")
    if missing_critical_fields:
        _add(
            "missing_critical_measurements",
            f"Missing critical measurement(s): {', '.join(str(f) for f in missing_critical_fields)}.",
        )
    if has_invalid_data:
        _add("physically_invalid_data", "One or more records failed physical validity or finiteness checks.")
    if isinstance(sensor_health, dict) and sensor_health.get("healthy") is False:
        reasons.append("unhealthy_sensor_telemetry")
        spec = ABSTENTION_REASON_SPECS["unhealthy_essential_sensors"]
        evidence_gaps.append("Sensor health screening flagged unhealthy essential telemetry.")
        needed.append(spec["needed"])
        next_steps.append(spec["next"])
    if conflicting_evidence:
        _add("conflicting_evidence", "Cross-stage or metric signals conflict.")
    if insufficient_history:
        _add("insufficient_history", "Dataset lacks sufficient chronological history for trend claims.")
    if missing_engineering_params:
        _add(
            "missing_engineering_parameters",
            f"Missing engineering parameter(s): {', '.join(str(p) for p in missing_engineering_params)}.",
        )

    if confidence_score is not None:
        try:
            conf = float(confidence_score)
            thresh = float(min_confidence)
            if conf < thresh:
                reasons.append("low_diagnostic_confidence")
        except (TypeError, ValueError):
            reasons.append("invalid_confidence_score")

    abstain = bool(reasons)
    return {
        "abstain": abstain,
        "reason_codes": reasons,
        "why_abstained": "; ".join(evidence_gaps) if evidence_gaps else (
            "Heuristic diagnostic confidence below threshold." if abstain else None
        ),
        "missing_or_unreliable_evidence": evidence_gaps,
        "needed_measurements": list(dict.fromkeys(needed)),
        "next_verification_steps": list(dict.fromkeys(next_steps)),
        "decision": "abstain_human_review_required" if abstain else "proceed_read_only_advisory",
        "min_confidence": float(min_confidence),
        "confidence_score": confidence_score,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }


def issue_abstention_certificate(
    reason_code: str,
    trigger_summary: str,
    user_request_excerpt: str = "",
    sensor_health: dict[str, Any] | None = None,
    safety_flag: str | None = None,
    confidence_score: float | None = None,
    prev_hash: str = GENESIS_HASH,
    timestamp_utc: str | None = None,
) -> dict[str, Any]:
    """Issue a SHA-256 audit-chain-linked abstention certificate."""
    payload: dict[str, Any] = {
        "reason_code": str(reason_code or "unspecified_abstention"),
        "trigger_summary": str(trigger_summary or "Automated abstention triggered."),
        "user_request_excerpt": str(user_request_excerpt or "")[:240],
        "sensor_healthy": sensor_health.get("healthy") if isinstance(sensor_health, dict) else None,
        "safety_flag": safety_flag,
        "confidence_score": confidence_score,
        "decision": "abstain_human_review_required",
    }
    audit_entry = build_audit_entry(
        event_type="abstention_certificate_issued",
        payload=payload,
        prev_hash=prev_hash,
        timestamp_utc=timestamp_utc,
    )
    cert_id = "ABST-" + hashlib.sha256(audit_entry["entry_hash"].encode("utf-8")).hexdigest()[:10].upper()

    return {
        "certificate_id": cert_id,
        "reason_code": payload["reason_code"],
        "trigger_summary": payload["trigger_summary"],
        "decision": "abstain_human_review_required",
        "required_human_action": (
            "Qualified RO process engineer must independently verify sensor integrity, "
            "safety boundaries, and field evidence before taking any operational action."
        ),
        "audit_entry": audit_entry,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }
