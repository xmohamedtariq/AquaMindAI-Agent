"""Evidence collection and read-only rule coverage for an RO investigation.

Missing is not false. Operator observations are assertions, not independently
verified measurements. The case library is not a validated fault classifier.
"""
from collections import Counter
from math import isfinite
from pathlib import Path
from typing import Any

from src.agent.state import AgentState
from src.knowledge.diagnostic_engine import SourceGroundedDiagnosticEngine, _condition_matches
from src.knowledge.evidence_adapter import EvidenceAdapterError, _read_vocabulary, _validate_declared_value

# Runtime-owned facts and all security/approval signals are not accepted from
# the public operator form. Operational assertions can never grant permissions.
RUNTIME_OWNED = frozenset({"raw_performance_change", "abnormal_pattern", "supported_pattern_match"})


def operator_evidence_schema(vocabulary_path: str | Path) -> list[dict[str, Any]]:
    return [dict(term) for name, term in _read_vocabulary(vocabulary_path).items()
            if term.get("semantics") == "observation" and name not in RUNTIME_OWNED]


def validate_operator_evidence(context: Any, vocabulary_path: str | Path) -> dict[str, Any]:
    """Only declared operational booleans/enums, no free text or security inputs."""
    if context is None:
        return {}
    if not isinstance(context, dict):
        raise EvidenceAdapterError("Operator evidence must be an object.")
    schema = {t["name"]: t for t in operator_evidence_schema(vocabulary_path)}
    if len(context) > len(schema):
        raise EvidenceAdapterError("Too many operator evidence fields.")
    result = {}
    for field, value in context.items():
        if field not in schema:
            raise EvidenceAdapterError("Unsupported or runtime-owned operator evidence field.")
        validated = _validate_declared_value(field=field, value=value, definition=schema[field])
        if validated != "unknown":
            result[field] = validated
    return result


def _latest_success(state: AgentState, source: str) -> dict[str, Any]:
    for observation in reversed(state.observations):
        if observation.get("source") == source:
            value = observation.get("content")
            return value if isinstance(value, dict) and value.get("success") is True else {}
    return {}


def _number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and isfinite(value)


def _direction(value: Any) -> str | None:
    if not _number(value):
        return None
    # Screening threshold, not an OEM fault or cleaning limit.
    return "down" if value <= -5 else "up" if value >= 5 else "stable"


def computed_evidence(state: AgentState) -> tuple[dict[str, Any], dict[str, str]]:
    """Derive only limited, documented observations from successful tools."""
    facts, sources = {}, {}
    normalization = _latest_success(state, "calculate_plant_kpis").get("normalization")
    if (isinstance(normalization, dict) and normalization.get("status") == "available"
            and normalization.get("method") == "filmtec_reference_screening_v1"
            and _number(normalization.get("record_count"))
            and _number(normalization.get("reference_count"))
            and normalization["reference_count"] >= 3
            and normalization["record_count"] > normalization["reference_count"]
            and normalization.get("valid_record_count") == normalization["record_count"]):
        delta = normalization.get("delta_pct") or {}
        if isinstance(delta, dict):
            for term, metric in (("permeate_flow_direction", "normalized_permeate_flow_m3_h"),
                                 ("salt_passage_direction", "normalized_salt_passage_pct"),
                                 ("pressure_drop_direction", "observed_differential_pressure_bar")):
                if term == "pressure_drop_direction" and normalization.get("differential_pressure_comparable") is not True:
                    continue
                direction = _direction(delta.get(metric))
                if direction is not None:
                    facts[term] = direction
                    sources[term] = ("phase02_comparable_observed_pressure_drop" if term == "pressure_drop_direction"
                                     else "phase02_reference_normalization")
            if all(term in facts for term in ("permeate_flow_direction", "salt_passage_direction")):
                facts["normalized_metrics_available"] = True
                facts["reference_conditions_available"] = True
                sources.update(normalized_metrics_available="phase02_reference_normalization",
                               reference_conditions_available="phase02_reference_normalization")
    validation = _latest_success(state, "validate_sensor_data")
    for field, key in (("invalid_timestamp", "invalid_timestamp_count"),
                       ("duplicate_timestamp", "duplicate_timestamp_count"),
                       ("nonnumeric_sensor_value", "coercion_failures"),
                       ("missing_sensor_value", "missing_values")):
        value = validation.get(key)
        positive = (_number(value) and value > 0) or (isinstance(value, dict) and any(_number(v) and v > 0 for v in value.values()))
        if positive:
            facts[field] = True
            sources[field] = "validate_sensor_data_detected_before_or_after_recovery"
    return facts, sources


def reconcile_rule_evidence(bundle: dict[str, Any], state: AgentState) -> dict[str, Any]:
    """Pass computed directional evidence into existing rules; keep recovery and
    normalization availability guards unchanged. Contradictory directions are
    withheld, never chosen by model or operator preference.
    """
    computed, sources = computed_evidence(state)
    facts = bundle["rule_evidence"]
    provenance = bundle["evidence_provenance"]
    conflicts = []
    for field, value in computed.items():
        if field in facts and facts[field] != value:
            conflicts.append({"field": field, "supplied": facts[field], "computed": value,
                              "computed_source": sources[field]})
            if field.endswith("_direction"):
                facts.pop(field)
                provenance.pop(field, None)
        elif field.endswith("_direction"):
            facts[field] = value
            provenance[field] = sources[field]
    # Never use a positive raw-normal flag to imply normal performance where
    # the corrected flow or salt-passage screening contradicts it.
    if (facts.get("raw_performance_change") is False
            and any(computed.get(f) in {"up", "down"} for f in ("permeate_flow_direction", "salt_passage_direction"))):
        facts.pop("raw_performance_change")
        provenance.pop("raw_performance_change", None)
    return {"computed": computed, "computed_provenance": sources, "conflicts": conflicts}


def _condition_state(facts: dict, condition) -> str:
    if condition.field not in facts or facts[condition.field] is None:
        return "missing"
    if _condition_matches(facts, condition):
        return "met"
    return "missing" if facts[condition.field] == "unknown" else "contradicted"


def _coverage(rule, facts):
    groups = [(c,) for c in rule.required_all] + list(rule.required_any_groups)
    met, missing, contradicted = [], [], []
    for group in groups:
        states = [(c.field, _condition_state(facts, c)) for c in group]
        if any(s == "met" for _, s in states):
            met.extend(f for f, s in states if s == "met")
        elif any(s == "missing" for _, s in states):
            missing.append(sorted({f for f, s in states if s == "missing"}))
        else:
            contradicted.extend(f for f, _ in states)
    status = "contradicted" if contradicted else "missing_evidence" if missing else "matched"
    return status, sorted(set(met)), missing, sorted(set(contradicted))


def build_activation(engine: SourceGroundedDiagnosticEngine, bundle: dict[str, Any],
                     reconciliation: dict[str, Any], vocabulary_path: str | Path) -> dict[str, Any]:
    """Screen all operational rules, expose exact matches and useful evidence gaps.
    Safety-policy rules are handled by the existing safety/runtime layer.
    Recovery flags and normalization availability are advisory here only.
    """
    facts = dict(bundle["rule_evidence"])
    provenance = dict(bundle["evidence_provenance"])
    conflicting = {item["field"] for item in reconciliation["conflicts"]}
    for field, value in reconciliation["computed"].items():
        if field not in facts and field not in conflicting:
            facts[field] = value
            provenance[field] = reconciliation["computed_provenance"][field]
    schema = {item["name"]: item for item in operator_evidence_schema(vocabulary_path)}
    actual = {match.rule_id for match in engine.match(facts)}
    counts = Counter()
    matches, candidates, coverage = [], [], []
    excluded = 0
    for rule in engine.rules:
        case = engine.case_library.get(rule.case_id)
        if case is None or case.implementation_status == "safety_policy" or case.domain == "agent_ot_security":
            excluded += 1
            continue
        status, met, missing, contrary = _coverage(rule, facts)
        if rule.rule_id in actual:
            status = "matched"
        counts[status] += 1
        row = {"rule_id": rule.rule_id, "case_id": case.case_id, "title": case.title,
               "domain": case.domain, "outcome_type": rule.outcome_type, "status": status,
               "matched_fields": met, "missing_groups": missing, "contradicted_fields": contrary,
               "source_ids": list(case.source_ids), "verification_required": True,
               "physical_action_authorized": False}
        coverage.append(row)
        if status == "matched":
            matches.append(row)
        elif status == "missing_evidence" and any(f not in RUNTIME_OWNED and f not in {"normalized_metrics_available", "reference_conditions_available"} for f in met):
            questions = [dict(schema[f]) for f in sorted({f for group in missing for f in group}) if f in schema]
            if questions:
                candidates.append({**row, "questions": questions})
    candidates.sort(key=lambda row: (-len(row["matched_fields"]), len(row["missing_groups"]), row["case_id"]))
    matches.sort(key=lambda row: (row["outcome_type"] not in {"guard", "data_quality"}, row["case_id"]))
    return {"mode": "evidence_coverage_screening", "operational_rule_count": len(coverage),
            "separate_safety_rule_count": excluded,
            "status_counts": {key: counts[key] for key in ("matched", "missing_evidence", "contradicted")},
            "evidence": facts, "provenance": provenance, "conflicts": reconciliation["conflicts"],
            "matches": matches, "candidates": candidates[:8], "coverage": coverage,
            "candidate_count": len(candidates), "verification_required": True, "physical_action_authorized": False,
            "policy_note": "Advisory rule coverage, not a probability or verified diagnosis. Operator assertions require independent review. Data-quality flags may describe recovered issues; no physical action is authorized."}
