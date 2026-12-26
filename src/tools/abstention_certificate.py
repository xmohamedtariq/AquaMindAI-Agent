"""Safety abstention gating and SHA-256 signed abstention certificates."""

from __future__ import annotations

import hashlib
from typing import Any

from src.tools.audit_chain import GENESIS_HASH, build_audit_entry


def should_abstain(
    sensor_health: dict[str, Any] | None = None,
    safety_blocked: bool = False,
    confidence_score: float | None = None,
    min_confidence: float = 0.65,
) -> dict[str, Any]:
    """Determine whether AquaMind must abstain and escalate to human review."""
    reasons: list[str] = []

    if safety_blocked:
        reasons.append("safety_policy_blocked")

    if isinstance(sensor_health, dict) and sensor_health.get("healthy") is False:
        reasons.append("unhealthy_sensor_telemetry")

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
