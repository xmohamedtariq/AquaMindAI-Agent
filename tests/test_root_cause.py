"""Phase 05: differential diagnosis screening; no field accuracy implied."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from src.agent.state import AgentState
from src.knowledge.diagnostic_engine import EvidenceCondition
from src.knowledge.root_cause import _condition, _group, build_root_cause_comparison, comparison_summary
from src.tools.reporting import build_incident_report
from tests.test_knowledge_activation import evaluate, with_normalization, unclassified
from tests.test_runtime_grounding import _engine, _anomaly_state, _broad_result


def review(context=None, base=None):
    return evaluate(_anomaly_state(context=context), base or unclassified())['root_cause_comparison']


def lookup(result, label):
    return next(h for h in result['hypotheses'] if h['label'] == label)


def mixed_context():
    return {'permeate_flow_direction': 'down', 'pressure_drop_direction': 'up',
            'bio_evidence': True, 'particulate_evidence': True, 'biofouling_stage': 'advanced'}


@pytest.mark.parametrize('observed,expected,status', [(True,True,'supports'),(False,True,'opposes'),
    (None,True,'missing'),('unknown','unknown','missing'),('stable','down','opposes'),('down','down','supports')])
def test_condition_distinguishes_evidence(observed, expected, status):
    row = _condition(EvidenceCondition('field','eq',expected), {'field':observed}, {'field':'fixture'}, set())
    assert row['status'] == status
    assert row['provenance'] == 'fixture'


def test_conflict_is_not_support_even_if_observation_matches():
    row = _condition(EvidenceCondition('field','eq',True), {'field':True}, {}, {'field'})
    assert row['status'] == 'conflicting'


@pytest.mark.parametrize('facts,status', [({'a':False,'b':True},'supports'),({'a':False,'b':False},'opposes'),
    ({'a':False},'unresolved'),({},'unresolved')])
def test_or_group_is_not_a_collection_of_mandatory_conditions(facts,status):
    assert _group([EvidenceCondition('a','eq',True),EvidenceCondition('b','eq',True)],facts,{},set())['status']==status


def test_no_evidence_never_invents_candidates():
    result = review()
    assert result['status'] == 'insufficient_comparative_evidence'
    assert not result['hypotheses'] and not result['next_checks']


def test_partial_evidence_is_ranked_but_not_supported():
    result = review({'metal_oxide_evidence': True})
    h = lookup(result,'metal_oxide_fouling')
    assert h['status'] == 'needs_evidence'
    assert h['cases'][0]['unresolved_groups']==1
    assert any(c['field']=='permeate_flow_direction' for c in result['next_checks'])


def test_positive_and_negative_evidence_are_distinct():
    result = review({'permeate_flow_direction':'down','metal_oxide_evidence':False})
    h = lookup(result,'metal_oxide_fouling')
    assert h['status']=='contradicted' and h['review_rank'] is None
    assert h['cases'][0]['opposing_groups']==1
    assert not any('metal_oxide_fouling' in c['affected_labels'] for c in result['next_checks'])


def test_specific_evidence_moves_hypothesis_to_supported():
    result = review({'permeate_flow_direction':'down','metal_oxide_evidence':True})
    h=lookup(result,'metal_oxide_fouling')
    assert h['status']=='rule_supported' and h['review_rank']==1
    assert h['cases'][0]['met_groups']==2
    assert result['supported_label_count']==1


def test_simultaneous_matches_remain_multiple_no_arbitrary_winner():
    result=review(mixed_context())
    assert result['status']=='multiple_supported_patterns'
    assert result['supported_label_count']==3
    assert {h['label'] for h in result['hypotheses'] if h['status']=='rule_supported'}=={'biofouling','mixed_fouling','particulate_fouling'}
    assert lookup(result,'biofouling')['review_rank']==lookup(result,'mixed_fouling')['review_rank']


def test_duplicate_cases_do_not_duplicate_fault_labels():
    result=review(mixed_context())
    labels=[h['label'] for h in result['hypotheses']]
    assert len(labels)==len(set(labels))
    assert len(lookup(result,'biofouling')['cases'])==2


def test_legacy_label_is_retained_without_fabricated_rule_support():
    result=review({},_broad_result())
    h=lookup(result,'scaling_or_colloidal_fouling')
    assert h['legacy_primary'] and h['status']=='needs_evidence'
    assert result['supported_label_count']==0


def test_legacy_pattern_contradiction_is_flagged():
    result=review({'permeate_flow_direction':'up'},_broad_result())
    assert result['initial_pattern_status']=='contradicted'
    assert result['status']=='reconcile_evidence'


def test_raw_cooling_confounds_legacy_pattern():
    r=evaluate(with_normalization(),_broad_result())['root_cause_comparison']
    assert r['normalization_caution'] and r['status']=='reconcile_evidence'
    assert r['initial_pattern_status']=='contradicted'


def test_normalization_conflict_is_withheld_and_prioritized():
    result=evaluate(with_normalization({'permeate_flow_direction':'up','metal_oxide_evidence':True},decline=True),unclassified())['root_cause_comparison']
    assert result['status']=='reconcile_evidence'
    assert 'permeate_flow_direction' in result['conflicting_fields']
    assert lookup(result,'metal_oxide_fouling')['status']=='needs_evidence'
    assert result['next_checks'][0]['field']=='permeate_flow_direction'
    assert result['next_checks'][0]['conflict']


def test_runtime_guard_blocks_comparison_and_no_promotion():
    output=evaluate(with_normalization({'temperature_shift':True,'normalized_metrics_available':False}))
    result=output['root_cause_comparison']
    assert result['status']=='blocked_by_guard'
    assert output['primary_hypothesis'] is None
    assert not result['hypotheses'] and not result['next_checks']


def test_operating_context_not_fault_candidates():
    r=review({'normalized_metrics_available':True},_broad_result())
    assert not {'normal_operation','operating_condition_change'} & {h['label'] for h in r['hypotheses']}
    assert r['context_findings']


def test_provenance_and_sources_follow_each_case():
    r=review({'permeate_flow_direction':'down','metal_oxide_evidence':True})
    h=lookup(r,'metal_oxide_fouling')['cases'][0]
    assert h['source_ids'] and h['verification_steps']
    assert all(c['provenance']=='structured_diagnostic_context' for g in h['groups'] for c in g['alternatives'])


def test_checks_deduplicate_label_counts_and_mark_operator_availability():
    r=review(mixed_context())
    fields=[c['field'] for c in r['next_checks']]
    assert len(fields)==len(set(fields))
    for check in r['next_checks']:
        assert check['affected_label_count']==len(set(check['affected_labels']))
        assert check['requirements']
        assert 'do not assume' in check['instruction']


def test_unknown_never_becomes_support_in_differential_layer():
    # Even if the legacy rule explicitly permits 'unknown'.
    assert _condition(EvidenceCondition('x','in',('stable','unknown')),{'x':'unknown'},{},set())['status']=='missing'


def test_no_probability_or_action_authority_anywhere():
    result=review(mixed_context())
    def walk(value):
        if isinstance(value,dict):
            assert 'probability' not in value and 'confidence' not in value
            if 'physical_action_authorized' in value: assert value['physical_action_authorized'] is False
            for v in value.values(): walk(v)
        elif isinstance(value,list):
            for v in value: walk(v)
    walk(result)
    json.dumps(result,allow_nan=False)


def test_deterministic_order_and_input_immutability():
    state=_anomaly_state(context=mixed_context())
    original=deepcopy(state.diagnostic_context)
    base=_broad_result(); before=deepcopy(base)
    a=evaluate(state,base); b=evaluate(state,base)
    assert a==b and state.diagnostic_context==original and base==before


def test_report_includes_review_and_cautious_summary():
    state=_anomaly_state(context=mixed_context())
    diagnosis=evaluate(state)
    state.add_observation('diagnose_issue',diagnosis)
    report=build_incident_report(state)['report']
    assert report['root_cause_comparison']==diagnosis['root_cause_comparison']
    assert 'not established' in report['executive_summary']
    assert report['primary_hypothesis']==diagnosis['primary_hypothesis']


def test_summary_reconciliation_is_not_a_confirmed_cause():
    assert 'reconciliation' in comparison_summary({'status':'reconcile_evidence'})


def test_simplified_api_exposes_review_even_without_completed_report():
    pytest.importorskip('mcp')
    from web_app import _simplify_result
    state=_anomaly_state(context=mixed_context())
    diagnosis=evaluate(state)
    state.add_observation('diagnose_issue',diagnosis)
    result=_simplify_result({'state':state},Path('data/normal_operation.csv'),'test')
    assert result['root_cause_comparison']==diagnosis['root_cause_comparison']
    json.dumps(result,allow_nan=False)
