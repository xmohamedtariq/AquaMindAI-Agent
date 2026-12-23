"""Differential diagnosis screening over the existing sourced rule library.

This is an advisory comparison, not a calibrated probability, causal model,
new diagnosis authority, or permission to act on equipment.
"""
from collections import defaultdict
from typing import Any

from src.knowledge.diagnostic_engine import SourceGroundedDiagnosticEngine, _condition_matches

CONTEXT_LABELS = frozenset({'normal_operation', 'operating_condition_change'})
STATUS_ORDER = {'rule_supported': 0, 'needs_evidence': 1, 'contradicted': 2}


def _condition(condition, facts, provenance, conflicts):
    field = condition.field
    observed = facts.get(field)
    if field in conflicts:
        status = 'conflicting'
    elif observed is None or observed == 'unknown':
        # Even if a legacy rule explicitly allows unknown, it is not evidence
        # in this stricter differential comparison.
        status = 'missing'
    else:
        status = 'supports' if _condition_matches(facts, condition) else 'opposes'
    return {'field': field, 'operator': condition.op,
            'expected': list(condition.value) if isinstance(condition.value, tuple) else condition.value,
            'observed': observed, 'provenance': provenance.get(field), 'status': status}


def _group(conditions, facts, provenance, conflicts):
    rows = [_condition(c, facts, provenance, conflicts) for c in conditions]
    statuses = {r['status'] for r in rows}
    # OR group: an opposing alternative is not a contradiction if another
    # alternative satisfies the group. Conflicting data never count as support.
    status = ('supports' if 'supports' in statuses else 'unresolved' if statuses & {'missing', 'conflicting'}
              else 'opposes')
    return {'status': status, 'alternatives': rows}


def _case(rule, case, facts, provenance, conflicts):
    groups = [_group([c], facts, provenance, conflicts) for c in rule.required_all]
    groups += [_group(g, facts, provenance, conflicts) for g in rule.required_any_groups]
    supporting = [_condition(c, facts, provenance, conflicts) for c in rule.supporting]
    met = sum(g['status'] == 'supports' for g in groups)
    opposing = sum(g['status'] == 'opposes' for g in groups)
    missing = len(groups) - met - opposing
    status = 'contradicted' if opposing else 'needs_evidence' if missing else 'rule_supported'
    return {'case_id': case.case_id, 'rule_id': rule.rule_id, 'title': case.title,
            'status': status, 'met_groups': met, 'required_groups': len(groups),
            'unresolved_groups': missing, 'opposing_groups': opposing,
            'groups': groups, 'optional_evidence': supporting,
            'source_ids': list(case.source_ids), 'verification_steps': list(case.reasoning_basis),
            'inference_note': case.inference_note, 'verification_required': True,
            'physical_action_authorized': False}


def _rank(case):
    # Order of review only; a short rule is not necessarily a better model.
    return (STATUS_ORDER[case['status']], -case['met_groups'], case['unresolved_groups'],
            case['opposing_groups'], case['case_id'])


def _rank_tie(case):
    return _rank(case)[:-1]


def _checks(hypotheses, operator_fields):
    """Suggest missing/conflicting required fields, grouped by affected labels.

    Distinct requirements are shown to the reviewer, not predicted information gain.
    Only viable cases are used. Repeated cases under a label do not inflate counts.
    """
    by_field = {}
    for hypothesis in hypotheses:
        if hypothesis['status'] == 'contradicted':
            continue
        label = hypothesis['label']
        for case in hypothesis['cases']:
            if case['status'] == 'contradicted':
                continue
            for group in case['groups']:
                if group['status'] != 'unresolved':
                    continue
                alternatives = sorted({r['field'] for r in group['alternatives'] if r['status'] in {'missing', 'conflicting'}})
                for condition in group['alternatives']:
                    if condition['status'] not in {'missing', 'conflicting'}:
                        continue
                    field = condition['field']
                    entry = by_field.setdefault(field, {'field': field, 'affected_labels': set(), 'requirements': [],
                        'operator_input_available': field in operator_fields, 'conflict': False})
                    entry['affected_labels'].add(label)
                    entry['conflict'] |= condition['status'] == 'conflicting'
                    requirement = {'label': label, 'case_id': case['case_id'], 'operator': condition['operator'],
                                   'expected': condition['expected'], 'any_of_fields': alternatives}
                    if requirement not in entry['requirements']:
                        entry['requirements'].append(requirement)
    for entry in by_field.values():
        entry['affected_labels'] = sorted(entry['affected_labels'])
        entry['affected_label_count'] = len(entry['affected_labels'])
        entry['instruction'] = ('Reconcile conflicting observations with independent evidence.' if entry['conflict'] else
                                'Obtain independent evidence; do not assume the expected value is observed.')
    return sorted(by_field.values(), key=lambda e: (not e['conflict'], -e['affected_label_count'], e['field']))


def build_root_cause_comparison(engine: SourceGroundedDiagnosticEngine, activation: dict[str, Any],
                                diagnosis: dict[str, Any], operator_fields=()) -> dict[str, Any]:
    """Compare distinct fault labels; keep context, risks and guards separate."""
    facts = activation['evidence']
    provenance = activation['provenance']
    conflicts = {r['field'] for r in activation.get('conflicts', [])}
    primary = diagnosis.get('primary_hypothesis')
    primary_label = primary.get('id') if isinstance(primary, dict) else None
    normalization = diagnosis.get('normalization_context') or {}
    normalized_caution = normalization.get('comparison') == 'raw_decline_not_supported_after_normalization'
    blocked = (diagnosis.get('source_grounding') or {}).get('fault_diagnosis_blocked') is True
    result = {'method': 'differential_rule_review_v1', 'status': 'insufficient_comparative_evidence',
              'legacy_primary_label': primary_label, 'initial_pattern_status': None, 'hypotheses': [], 'context_findings': [], 'next_checks': [],
              'supported_label_count': 0, 'viable_label_count': 0,
              'conflicting_fields': sorted(conflicts), 'normalization_caution': normalized_caution,
              'verification_required': True, 'physical_action_authorized': False,
              'policy_note': 'Review order is based on required rule groups, not fault probability or causal proof. Missing or conflicting observations do not support a rule. Opposing evidence excludes only that rule pattern, not the physical fault. Operator observations and screening estimates require independent verification.'}
    if blocked:
        result['status'] = 'blocked_by_guard'
        result['policy_note'] += ' Fault comparison is withheld because an existing diagnostic guard blocked the investigation.'
        return result
    labels = defaultdict(list)
    for rule in engine.rules:
        if rule.outcome_type != 'diagnosis' or rule.blocks_fault_diagnosis:
            continue
        case = engine.case_library.get(rule.case_id)
        if case is None or case.implementation_status == 'safety_policy' or case.domain == 'agent_ot_security':
            continue
        reviewed = _case(rule, case, facts, provenance, conflicts)
        if case.expected_label in CONTEXT_LABELS:
            if reviewed['met_groups'] or reviewed['status'] == 'rule_supported':
                result['context_findings'].append(reviewed)
            continue
        # Show relevant rule patterns, including contrary evidence for the
        # legacy label. Do not populate the list from a complete absence of evidence.
        if reviewed['met_groups'] or case.expected_label == primary_label:
            labels[case.expected_label].append(reviewed)
    for label, cases in labels.items():
        cases.sort(key=_rank)
        best = cases[0]
        result['hypotheses'].append({'label': label, 'status': best['status'], 'best_case_id': best['case_id'],
                                     'legacy_primary': label == primary_label, 'cases': cases,
                                     'review_rank': None, 'verification_required': True, 'physical_action_authorized': False})
    hypotheses = result['hypotheses']
    hypotheses.sort(key=lambda h: _rank_tie(h['cases'][0]) + (h['label'],))
    rank, previous = 0, None
    for h in hypotheses:
        if h['status'] == 'contradicted':
            continue
        current = _rank_tie(h['cases'][0])
        if current != previous:
            rank += 1
            previous = current
        h['review_rank'] = rank
    supported = [h for h in hypotheses if h['status'] == 'rule_supported']
    viable = [h for h in hypotheses if h['status'] != 'contradicted']
    initial = next((h for h in hypotheses if h['legacy_primary']), None)
    result['initial_pattern_status'] = initial['status'] if initial else None
    if conflicts or normalized_caution or result['initial_pattern_status'] == 'contradicted':
        result['status'] = 'reconcile_evidence'
    elif len(supported) > 1:
        result['status'] = 'multiple_supported_patterns'
    elif supported:
        result['status'] = 'supported_pattern_requires_verification'
    elif viable:
        result['status'] = 'additional_evidence_required'
    result['next_checks'] = _checks(hypotheses, set(operator_fields))
    result['context_findings'].sort(key=_rank)
    result['supported_label_count'] = len(supported)
    result['viable_label_count'] = len(viable)
    return result


def comparison_summary(result: dict[str, Any]) -> str:
    """Concise, evidence-only summary, including uncertainty in the legacy conclusion."""
    status = result.get('status')
    if status == 'blocked_by_guard':
        return 'Differential diagnosis withheld by the existing diagnostic guard.'
    if status == 'reconcile_evidence':
        return 'Differential review requires evidence reconciliation before relying on any fault hypothesis.'
    if status == 'multiple_supported_patterns':
        return f"Differential review found {result['supported_label_count']} distinct rule-supported patterns; their coexistence or relative likelihood is not established."
    if status == 'supported_pattern_requires_verification':
        return 'Differential review found a rule-supported pattern; independent verification remains necessary.'
    if status == 'additional_evidence_required':
        return 'Differential review found incomplete candidate patterns; obtain the listed evidence before resolving the cause.'
    return 'Differential review found no sufficiently supported competing fault pattern.'
