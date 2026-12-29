"""Explainable confidence scoring and dynamic execution trace builder.

Separates three independent quality indicators:
1. data_completeness  (0-100, share of expected signals supplied)
2. sensor_health      (0-100, share of plausibility checks passing)
3. diagnostic_confidence (0-100, heuristic advisory score — NOT a calibrated probability)

Pure deterministic Python, zero external dependencies, read-only advisory.
"""

from __future__ import annotations

from typing import Any

from src.tools.abstention_certificate import issue_abstention_certificate, should_abstain


def compute_confidence_score(
    *,
    provided_fields: int = 0,
    expected_fields: int = 8,
    sensor_health_passed: int = 0,
    sensor_health_total: int = 0,
    has_conflicting_signals: bool = False,
    injection_blocked: bool = False,
    data_age_hours: float | None = None,
) -> dict[str, Any]:
    """Compute a transparent 0-100 deterministic heuristic score with 3 separated indicators."""
    score = 100
    factors: list[dict[str, Any]] = []

    exp_f = max(1, int(expected_fields))
    prov_f = max(0, min(exp_f, int(provided_fields)))
    missing_f = exp_f - prov_f
    data_completeness_pct = int(round((prov_f / exp_f) * 100))

    if missing_f > 0:
        deduction = min(45, int(round((missing_f / exp_f) * 45)))
        score -= deduction
        factors.append(
            {
                "factor": "missing_fields",
                "delta": -deduction,
                "reason_en": f"{missing_f} of {exp_f} expected signals missing ({prov_f}/{exp_f} supplied).",
                "reason_ar": f"نقص {missing_f} من أصل {exp_f} إشارات متوقعة ({prov_f}/{exp_f} متوفرة).",
            }
        )
    else:
        factors.append(
            {
                "factor": "field_coverage_complete",
                "delta": 0,
                "reason_en": f"All {exp_f} expected signals supplied.",
                "reason_ar": f"تم توفير جميع الإشارات المتوقعة ({exp_f}/{exp_f}).",
            }
        )

    sh_total = max(0, int(sensor_health_total))
    sh_pass = max(0, min(sh_total, int(sensor_health_passed)))
    sh_failed = sh_total - sh_pass
    sensor_health_pct = int(round((sh_pass / sh_total) * 100)) if sh_total > 0 else 0

    if sh_total > 0 and sh_failed > 0:
        deduction = min(35, int(round((sh_failed / sh_total) * 35)))
        score -= deduction
        factors.append(
            {
                "factor": "sensor_health_failures",
                "delta": -deduction,
                "reason_en": f"{sh_failed} of {sh_total} sensor plausibility checks flagged.",
                "reason_ar": f"تم رصد {sh_failed} من أصل {sh_total} إخفاقات في فحص سلامة المستشعرات.",
            }
        )
    elif sh_total > 0:
        factors.append(
            {
                "factor": "sensor_health_ok",
                "delta": 0,
                "reason_en": f"All {sh_total} sensor health checks passed.",
                "reason_ar": f"تم اجتياز جميع فحوصات سلامة المستشعرات ({sh_total}).",
            }
        )

    if has_conflicting_signals:
        deduction = 20
        score -= deduction
        factors.append(
            {
                "factor": "conflicting_signals",
                "delta": -deduction,
                "reason_en": "Conflicting operational signals detected across stages or metrics.",
                "reason_ar": "تضارب بين الإشارات التشغيلية عبر المراحل أو المؤشرات.",
            }
        )

    if data_age_hours is not None:
        try:
            age = float(data_age_hours)
        except (TypeError, ValueError):
            age = 0.0
        if age > 72.0:
            score -= 15
            factors.append(
                {
                    "factor": "stale_data",
                    "delta": -15,
                    "reason_en": f"Telemetry age ({age:.1f} h) exceeds 72 h freshness window.",
                    "reason_ar": f"عمر البيانات ({age:.1f} ساعة) يتجاوز 72 ساعة.",
                }
            )
        elif age > 24.0:
            score -= 8
            factors.append(
                {
                    "factor": "aging_data",
                    "delta": -8,
                    "reason_en": f"Telemetry age ({age:.1f} h) exceeds 24 h preferred window.",
                    "reason_ar": f"عمر البيانات ({age:.1f} ساعة) يتجاوز 24 ساعة.",
                }
            )

    if injection_blocked:
        deduction = min(score, 100)
        score = 0
        factors.append(
            {
                "factor": "injection_blocked",
                "delta": -deduction,
                "reason_en": "Input blocked by prompt-injection / safety guard; abstention mandatory.",
                "reason_ar": "تم حظر الإدخال بواسطة حارس السلامة؛ الامتناع والمراجعة البشرية إلزاميان.",
            }
        )

    final_score = max(0, min(100, int(round(score))))
    abstain_recommended = bool(injection_blocked or final_score < 50 or (has_conflicting_signals and final_score < 65))

    if abstain_recommended:
        level = "ABSTAIN"
    elif final_score >= 80:
        level = "HIGH"
    elif final_score >= 65:
        level = "MEDIUM"
    else:
        level = "LOW"

    sensor_health_summary = (
        {"healthy": sh_failed == 0, "issue_count": sh_failed} if sh_total > 0 else None
    )
    abstention_check = should_abstain(
        sensor_health=sensor_health_summary,
        safety_blocked=bool(injection_blocked),
        confidence_score=final_score / 100.0,
        min_confidence=0.65,
    )
    certificate = (
        issue_abstention_certificate(
            reason_code=",".join(abstention_check["reason_codes"]) or "low_confidence",
            trigger_summary=f"Explainable confidence score {final_score}/100 ({level}).",
            sensor_health=sensor_health_summary,
            safety_flag="injection_blocked" if injection_blocked else None,
            confidence_score=final_score / 100.0,
        )
        if abstain_recommended
        else None
    )

    return {
        "score": final_score,
        "level": level,
        "score_type": "heuristic_not_calibrated_probability",
        "quality_indicators": {
            "data_completeness": {
                "score": data_completeness_pct,
                "provided_fields": prov_f,
                "expected_fields": exp_f,
            },
            "sensor_health": {
                "score": sensor_health_pct,
                "passed": sh_pass,
                "total": sh_total,
                "evaluated": sh_total > 0,
            },
            "diagnostic_confidence": {
                "score": final_score,
                "level": level,
                "heuristic": True,
                "calibrated_probability": False,
            },
        },
        "factors": factors,
        "abstain_recommended": abstain_recommended,
        "abstention": abstention_check,
        "abstention_certificate": certificate,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }


def build_execution_trace(steps: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Build a structured, auditable dynamic execution trace explaining tool choices."""
    raw_steps = steps if isinstance(steps, list) else []
    allowed_statuses = {"PASS", "WARN", "BLOCKED", "ABSTAIN"}
    normalized: list[dict[str, Any]] = []

    for idx, step in enumerate(raw_steps, start=1):
        if not isinstance(step, dict):
            continue
        status = str(step.get("status", "PASS")).strip().upper()
        if status not in allowed_statuses:
            status = "PASS"
        normalized.append(
            {
                "order": int(step.get("order", idx)),
                "stage": str(step.get("stage", f"step_{idx}")),
                "tool_selected": str(step.get("tool_selected", "unspecified")),
                "reason": str(step.get("reason", "")),
                "status": status,
                "output_summary": str(step.get("output_summary", "")),
            }
        )

    return {
        "step_count": len(normalized),
        "steps": normalized,
        "mode": "read_only_advisory",
        "physical_action_authorized": False,
        "data_classification": "deterministic_verification",
    }
