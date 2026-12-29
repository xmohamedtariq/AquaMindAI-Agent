"""Unified LLM Gateway enforcing safety, auth, budget, grounding, and audit logging.

All LLM calls outside AquaMindRuntime (e.g. web_app.py knowledge/follow-up QA)
must pass through invoke_llm_gateway() so prompt-injection guards, RBAC checks,
per-task cost caps, output grounding, and audit logging are never bypassed.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Callable

from src.safety.auth import has_permission, is_auth_enabled
from src.safety.injection_guard import inspect_input
from src.tools.audit_chain import build_audit_entry

DEFAULT_MAX_COST_USD = 0.10
DEFAULT_MODEL = "gemini-3.5-flash-lite"


def _check_output_grounding(text: str, source_ids: list[str]) -> dict[str, Any]:
    if not source_ids:
        return {"grounded": True, "cited_ids": [], "status": "no_sources_required"}
    cited = [sid for sid in source_ids if sid and sid in text]
    return {
        "grounded": bool(cited),
        "cited_ids": cited,
        "status": "cited" if cited else "unverified_claims_flag",
    }


def invoke_llm_gateway(
    *,
    prompt: str,
    evidence: dict[str, Any] | None = None,
    context: dict[str, Any] | None = None,
    model: str | None = None,
    auth_claims: dict[str, Any] | None = None,
    max_cost_usd: float = DEFAULT_MAX_COST_USD,
    estimated_cost_usd: float = 0.00062,
    timeout_seconds: float = 20.0,
    caller: str = "web_app",
    llm_callable: Callable[[str, str, dict[str, Any]], str] | None = None,
) -> dict[str, Any]:
    """Execute an LLM call through the unified 5-stage governance gateway."""
    t0 = time.monotonic()
    selected_model = model or os.getenv("AQUAMIND_LLM_MODEL", DEFAULT_MODEL)
    ev = evidence if isinstance(evidence, dict) else {}
    source_ids = [
        str(s.get("id", ""))
        for s in (ev.get("sources") or [])
        if isinstance(s, dict) and s.get("id")
    ]

    def _audit(outcome: str, extra: dict[str, Any]) -> dict[str, Any]:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        payload = {
            "caller": caller,
            "model": selected_model,
            "outcome": outcome,
            "latency_ms": latency_ms,
            "timeout_seconds": timeout_seconds,
            **extra,
        }
        return build_audit_entry(
            event_type="llm_gateway_call",
            payload=payload,
            actor_id=(auth_claims or {}).get("sub"),
            role=(auth_claims or {}).get("role"),
            tenant_id=(auth_claims or {}).get("tenant_id"),
        )

    # 1. Pre-call input validation & prompt-injection guard
    guard = inspect_input(str(prompt or ""), source=f"llm_gateway:{caller}")
    if not guard.safe:
        return {
            "ok": False,
            "text": None,
            "blocked": True,
            "reason": f"Prompt injection blocked: {guard.reason}",
            "grounding": None,
            "cost_usd": 0.0,
            "audit_entry": _audit("blocked_injection", {"reason": guard.reason}),
        }

    # 2. Auth / RBAC permission check when strict auth is enabled
    if is_auth_enabled():
        if not isinstance(auth_claims, dict) or not has_permission(str(auth_claims.get("role", "")), "diagnose"):
            return {
                "ok": False,
                "text": None,
                "blocked": True,
                "reason": "Unauthorized or insufficient role permission for LLM call.",
                "grounding": None,
                "cost_usd": 0.0,
                "audit_entry": _audit("blocked_auth", {}),
            }

    # 3. Cost / budget cap enforcement
    if float(estimated_cost_usd) > float(max_cost_usd):
        return {
            "ok": False,
            "text": None,
            "blocked": True,
            "reason": f"Estimated cost ${estimated_cost_usd:.6f} exceeds cap ${max_cost_usd:.6f}.",
            "grounding": None,
            "cost_usd": 0.0,
            "audit_entry": _audit("blocked_budget", {"estimated_cost_usd": estimated_cost_usd}),
        }

    # 4. Invoke provider (injected callable or Gemini SDK when key present)
    compact = {
        "question": prompt,
        "knowledge_cases": (ev.get("cases") or [])[:5],
        "knowledge_sources": (ev.get("sources") or [])[:5],
        "investigation_context": context or {},
    }
    system = (
        "You are AquaMindAI-Agent, a read-only reverse-osmosis intelligence agent. "
        "Answer using only supplied grounded evidence. Cite source IDs in square brackets. "
        "Never authorize physical plant control, setpoint changes, dosing, or CIP."
    )
    text: str | None = None
    try:
        if llm_callable is not None:
            text = llm_callable(selected_model, system, compact)
        elif os.getenv("GEMINI_API_KEY"):
            from google import genai

            client = genai.Client()
            response = client.models.generate_content(
                model=selected_model,
                contents=json.dumps(compact, ensure_ascii=False),
                config={
                    "system_instruction": system,
                    "temperature": 0.15,
                    "max_output_tokens": 700,
                },
            )
            raw_text = getattr(response, "text", None)
            text = raw_text.strip() if isinstance(raw_text, str) and raw_text.strip() else None
        else:
            return {
                "ok": False,
                "text": None,
                "blocked": False,
                "reason": "No LLM provider configured (GEMINI_API_KEY unset).",
                "grounding": None,
                "cost_usd": 0.0,
                "audit_entry": _audit("skipped_no_key", {}),
            }
    except Exception as exc:
        return {
            "ok": False,
            "text": None,
            "blocked": False,
            "reason": f"LLM invocation failed: {type(exc).__name__}",
            "grounding": None,
            "cost_usd": 0.0,
            "audit_entry": _audit("provider_error", {"error_type": type(exc).__name__}),
        }

    # 5. Output grounding check + structured audit log
    grounding = _check_output_grounding(text or "", source_ids)
    return {
        "ok": bool(text),
        "text": text,
        "blocked": False,
        "reason": None,
        "grounding": grounding,
        "cost_usd": float(estimated_cost_usd) if text else 0.0,
        "audit_entry": _audit(
            "success" if text else "empty_output",
            {"cost_usd": float(estimated_cost_usd) if text else 0.0, "grounding": grounding["status"]},
        ),
    }
