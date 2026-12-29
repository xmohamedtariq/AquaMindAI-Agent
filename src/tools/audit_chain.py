"""Deterministic SHA-256 hash-chained audit ledger for AquaMindAI-Agent.

Provides canonical JSON hashing, append-only event chaining, optional actor/
plant/tenant metadata, and tamper detection for advisory reports and safety
abstention certificates.

Integrity disclosure:
    An unsigned SHA-256 hash chain is tamper-evident against edits to existing
    entries; it does not prove authenticity against a full-chain rewrite.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

GENESIS_HASH = "0" * 64
INTEGRITY_DISCLOSURE = (
    "Unsigned SHA-256 hash chain is tamper-evident against edits to existing entries; "
    "it does not prove authenticity against a full-chain rewrite."
)


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _canonical_json(data: Any) -> str:
    return json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _sha256_entry(
    *,
    event_type: str,
    timestamp_utc: str,
    prev_hash: str,
    payload: dict[str, Any],
) -> str:
    material = {
        "event_type": event_type,
        "timestamp_utc": timestamp_utc,
        "prev_hash": prev_hash,
        "payload": payload,
    }
    encoded = _canonical_json(material).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_audit_entry(
    event_type: str,
    payload: dict[str, Any],
    prev_hash: str = GENESIS_HASH,
    timestamp_utc: str | None = None,
    *,
    actor_id: str | None = None,
    role: str | None = None,
    plant_id: str | None = None,
    tenant_id: str | None = None,
    source_version: str | None = None,
) -> dict[str, Any]:
    """Build a single deterministically hashed audit chain entry."""
    ts = str(timestamp_utc).strip() if timestamp_utc else _utc_now()
    safe_event = str(event_type or "advisory_event").strip() or "advisory_event"
    safe_prev = str(prev_hash or GENESIS_HASH).strip() or GENESIS_HASH
    safe_payload = dict(payload) if isinstance(payload, dict) else {"value": payload}
    metadata: dict[str, str] = {}
    for k, v in (
        ("actor_id", actor_id),
        ("role", role),
        ("plant_id", plant_id),
        ("tenant_id", tenant_id),
        ("source_version", source_version),
    ):
        if v:
            metadata[k] = str(v)
    if metadata:
        safe_payload["_meta"] = metadata
    entry_hash = _sha256_entry(
        event_type=safe_event,
        timestamp_utc=ts,
        prev_hash=safe_prev,
        payload=safe_payload,
    )
    return {
        "event_type": safe_event,
        "timestamp_utc": ts,
        "prev_hash": safe_prev,
        "payload": safe_payload,
        "entry_hash": entry_hash,
        "integrity_disclosure": INTEGRITY_DISCLOSURE,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }


def append_audit_event(
    chain: list[dict[str, Any]],
    event_type: str,
    payload: dict[str, Any],
    timestamp_utc: str | None = None,
    *,
    actor_id: str | None = None,
    role: str | None = None,
    plant_id: str | None = None,
    tenant_id: str | None = None,
    source_version: str | None = None,
) -> list[dict[str, Any]]:
    """Return a new list with the next hash-linked audit entry appended."""
    existing = list(chain) if isinstance(chain, list) else []
    prev_hash = str(existing[-1].get("entry_hash", GENESIS_HASH)) if existing else GENESIS_HASH
    entry = build_audit_entry(
        event_type=event_type,
        payload=payload,
        prev_hash=prev_hash,
        timestamp_utc=timestamp_utc,
        actor_id=actor_id,
        role=role,
        plant_id=plant_id,
        tenant_id=tenant_id,
        source_version=source_version,
    )
    existing.append(entry)
    return existing


def verify_audit_chain(chain: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify hash continuity and payload integrity across an audit chain."""
    if not isinstance(chain, list):
        return {
            "valid": False,
            "entry_count": 0,
            "tampered_index": 0,
            "reason": "Audit chain must be a list of entries.",
            "integrity_disclosure": INTEGRITY_DISCLOSURE,
            "mode": "read_only_advisory",
            "physical_action_authorized": False,
            "data_classification": "deterministic_verification",
        }

    expected_prev = GENESIS_HASH
    for idx, entry in enumerate(chain):
        if not isinstance(entry, dict):
            return {
                "valid": False,
                "entry_count": len(chain),
                "tampered_index": idx,
                "reason": f"Entry at index {idx} is not a mapping.",
                "integrity_disclosure": INTEGRITY_DISCLOSURE,
                "mode": "read_only_advisory",
                "physical_action_authorized": False,
                "data_classification": "deterministic_verification",
            }
        actual_prev = str(entry.get("prev_hash", ""))
        if actual_prev != expected_prev:
            return {
                "valid": False,
                "entry_count": len(chain),
                "tampered_index": idx,
                "reason": f"Previous hash mismatch at index {idx}.",
                "integrity_disclosure": INTEGRITY_DISCLOSURE,
                "mode": "read_only_advisory",
                "physical_action_authorized": False,
                "data_classification": "deterministic_verification",
            }
        recomputed = _sha256_entry(
            event_type=str(entry.get("event_type", "")),
            timestamp_utc=str(entry.get("timestamp_utc", "")),
            prev_hash=actual_prev,
            payload=entry.get("payload") if isinstance(entry.get("payload"), dict) else {"value": entry.get("payload")},
        )
        actual_hash = str(entry.get("entry_hash", ""))
        if actual_hash != recomputed:
            return {
                "valid": False,
                "entry_count": len(chain),
                "tampered_index": idx,
                "reason": f"Entry hash mismatch (payload or metadata modified) at index {idx}.",
                "integrity_disclosure": INTEGRITY_DISCLOSURE,
                "mode": "read_only_advisory",
                "physical_action_authorized": False,
                "data_classification": "deterministic_verification",
            }
        expected_prev = actual_hash

    return {
        "valid": True,
        "entry_count": len(chain),
        "tampered_index": None,
        "reason": None,
        "integrity_disclosure": INTEGRITY_DISCLOSURE,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }
