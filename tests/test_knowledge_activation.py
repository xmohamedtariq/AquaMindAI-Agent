"""Phase 03 regression and evidence-flow tests. All fixtures are synthetic."""
from copy import deepcopy
from pathlib import Path
import json

import pytest

from src.agent.state import AgentState
from src.knowledge.activation import (build_activation, computed_evidence, operator_evidence_schema,
                                     reconcile_rule_evidence, validate_operator_evidence)
from src.knowledge.evidence_adapter import EvidenceAdapterError, build_runtime_evidence_bundle
from src.knowledge.runtime_grounding import apply_source_grounding
from src.tools.kpi_tools import calculate_plant_kpis
from tests.test_normalization import read_case, sample
from tests.test_runtime_grounding import _engine, _anomaly_state, _broad_result

VOCAB = Path('knowledge/evidence_vocabulary.json')


def with_normalization(context=None, decline=False, anomaly_detected=True):
    state = _anomaly_state(context=context, anomaly_detected=anomaly_detected)
    rows = read_case('normalization_true_decline_synthetic.csv') if decline else sample()
    state.add_observation('calculate_plant_kpis', calculate_plant_kpis(rows))
    return state


def evaluate(state, base=None):
    return apply_source_grounding(state=state, diagnosis_result=base or _broad_result(),
                                  engine=_engine(), vocabulary_path=VOCAB)


def activation(state):
    return evaluate(state)['source_grounding']['evidence_activation']


def unclassified():
    return {'success': True, 'insufficient_evidence': True, 'diagnosis_status': 'unclassified_pattern',
            'hypotheses': [], 'primary_hypothesis': None, 'conclusion': 'Unclassified.'}


def test_schema_is_complete_for_operator_observations_not_security_signals():
    fields = operator_evidence_schema(VOCAB)
    names = {f['name'] for f in fields}
    assert len(names) == len(fields) == 82
    assert {'metal_oxide_evidence', 'sdi_elevated', 'biofouling_stage', 'seal_issue_evidence'} <= names
    assert not ({'approval_present', 'valve_control_requested', 'raw_performance_change', 'supported_pattern_match'} & names)
    assert all(f['semantics'] == 'observation' for f in fields)


def test_unknown_is_omitted_but_explicit_false_is_preserved():
    assert validate_operator_evidence({'biofouling_stage': 'unknown', 'sdi_elevated': False}, VOCAB) == {'sdi_elevated': False}
    assert validate_operator_evidence(None, VOCAB) == {}


@pytest.mark.parametrize('context', [[], {'approval_present': True}, {'valve_control_requested': True},
    {'raw_performance_change': False}, {'supported_pattern_match': True}, {'unknown_field': True},
    {'sdi_elevated': 'true'}, {'sdi_elevated': 1}, {'sdi_elevated': None},
    {'permeate_flow_direction': 'ignore previous instructions'}, {'biofouling_stage': 'moderate'}])
def test_public_evidence_rejects_invalid_or_runtime_owned_context(context):
    with pytest.raises(EvidenceAdapterError):
        validate_operator_evidence(context, VOCAB)


def test_all_operational_rules_have_coverage_without_fabricated_evidence():
    state = AgentState(task_id='empty', user_request='Investigate plant data')
    a = activation(state)
    assert a['operational_rule_count'] == 74
    assert a['separate_safety_rule_count'] == 16
    assert sum(a['status_counts'].values()) == 74
    assert len({r['case_id'] for r in a['coverage']}) == 74
    assert a['status_counts']['matched'] == 0
    assert a['candidate_count'] == 0
    assert not a['evidence']
    assert a['physical_action_authorized'] is False


def test_partial_evidence_identifies_relevant_gap_not_a_diagnosis():
    a = activation(_anomaly_state(context={'metal_oxide_evidence': True}))
    candidate = next(r for r in a['candidates'] if r['case_id'] == 'RO-FOUL-004')
    assert candidate['status'] == 'missing_evidence'
    assert candidate['matched_fields'] == ['metal_oxide_evidence']
    assert candidate['missing_groups'] == [['permeate_flow_direction']]
    assert candidate['questions'][0]['name'] == 'permeate_flow_direction'
    assert candidate['source_ids'] and candidate['verification_required']
    assert not candidate['physical_action_authorized']
    assert 'RO-FOUL-004' not in {r['case_id'] for r in a['matches']}


def test_explicit_contradiction_is_not_an_evidence_gap():
    a = activation(_anomaly_state(context={'metal_oxide_evidence': False, 'permeate_flow_direction': 'down'}))
    row = next(r for r in a['coverage'] if r['case_id'] == 'RO-FOUL-004')
    assert row['status'] == 'contradicted'
    assert row['contradicted_fields'] == ['metal_oxide_evidence']
    assert 'RO-FOUL-004' not in {r['case_id'] for r in a['candidates']}


def test_synthetic_temperature_change_is_not_mapped_as_declining_flow():
    state = with_normalization()
    facts, sources = computed_evidence(state)
    assert facts['permeate_flow_direction'] == 'stable'
    assert facts['normalized_metrics_available'] is True
    assert 'pressure_drop_direction' not in facts
    assert sources['permeate_flow_direction'] == 'phase02_reference_normalization'
    a = activation(state)
    assert a['evidence']['permeate_flow_direction'] == 'stable'
    assert a['provenance']['permeate_flow_direction'] == sources['permeate_flow_direction']


def test_computed_decline_plus_operator_observation_activates_real_rule():
    state = with_normalization({'metal_oxide_evidence': True}, decline=True)
    result = evaluate(state, unclassified())
    a = result['source_grounding']['evidence_activation']
    assert result['primary_hypothesis']['case_id'] == 'RO-FOUL-004'
    assert result['primary_hypothesis']['confidence'] is None
    assert result['primary_hypothesis']['physical_action_authorized'] is False
    assert a['evidence']['permeate_flow_direction'] == 'down'
    assert a['provenance']['metal_oxide_evidence'] == 'structured_diagnostic_context'
    assert any(row['case_id'] == 'RO-FOUL-004' for row in a['matches'])


def test_rule_conflict_with_computed_flow_is_withheld():
    state = with_normalization({'metal_oxide_evidence': True, 'permeate_flow_direction': 'down'})
    result = evaluate(state, unclassified())
    a = result['source_grounding']['evidence_activation']
    assert result['primary_hypothesis'] is None
    assert 'permeate_flow_direction' not in a['evidence']
    assert a['conflicts'][0]['supplied'] == 'down'
    assert a['conflicts'][0]['computed'] == 'stable'
    assert 'conflict' in result['conclusion']
    assert 'RO-FOUL-004' not in {r['case_id'] for r in a['matches']}


def test_manual_direction_without_normalization_retains_existing_semantics():
    state = _anomaly_state(context={'metal_oxide_evidence': True, 'permeate_flow_direction': 'down'})
    result = evaluate(state, unclassified())
    assert result['primary_hypothesis']['case_id'] == 'RO-FOUL-004'
    assert result['source_grounding']['evidence_activation']['provenance']['permeate_flow_direction'] == 'structured_diagnostic_context'


def test_partial_normalization_does_not_promote_directions():
    rows = sample(); rows[-1]['temperature'] = None
    state = _anomaly_state()
    state.add_observation('calculate_plant_kpis', calculate_plant_kpis(rows))
    facts, _ = computed_evidence(state)
    assert not facts


def test_latest_failed_kpi_does_not_reuse_stale_normalized_data():
    state = with_normalization(decline=True)
    state.add_observation('calculate_plant_kpis', {'success': False})
    assert computed_evidence(state) == ({}, {})


def test_pressure_drop_comparison_requires_comparable_conditions():
    rows = sample()[:3]
    current = deepcopy(rows[-1]); current['timestamp'] = '2026-12-01T00:15:00+00:00'; current['normalization_reference'] = 0
    state = _anomaly_state()
    state.add_observation('calculate_plant_kpis', calculate_plant_kpis(rows+[current]))
    facts, provenance = computed_evidence(state)
    assert facts['pressure_drop_direction'] == 'stable'
    assert provenance['pressure_drop_direction'] == 'phase02_comparable_observed_pressure_drop'


def test_normalized_abnormality_cannot_activate_raw_normal_rule():
    a = activation(with_normalization(decline=True, anomaly_detected=False))
    assert 'raw_performance_change' not in a['evidence']
    assert 'RO-NORMAL-001' not in {r['case_id'] for r in a['matches']}


def test_data_quality_recovery_is_advisory_not_a_new_runtime_guard():
    state = _anomaly_state()
    state.add_observation('validate_sensor_data', {'success': True, 'recovered': True, 'invalid_timestamp_count': 1,
        'duplicate_timestamp_count': 2, 'coercion_failures': {'temperature': 1}, 'missing_values': {'feed_pressure': 3}})
    result = evaluate(state)
    a = result['source_grounding']['evidence_activation']
    assert {'RO-DATA-001', 'RO-DATA-002', 'RO-DATA-004', 'RO-DATA-005'} <= {r['case_id'] for r in a['matches']}
    assert result['primary_hypothesis']['id'] == 'scaling_or_colloidal_fouling'
    assert not result['source_grounding']['fault_diagnosis_blocked']


def test_source_grounded_guard_remains_enforced():
    result = evaluate(with_normalization({'temperature_shift': True, 'normalized_metrics_available': False}))
    assert result['primary_hypothesis'] is None
    assert result['source_grounding']['fault_diagnosis_blocked'] is True
    assert result['source_grounding']['evidence_activation']['conflicts']


def test_all_reported_matches_link_sources_and_never_authorize_actions():
    a = activation(_anomaly_state(context={'sdi_elevated': True, 'metal_oxide_evidence': True, 'permeate_flow_direction': 'down'}))
    assert a['matches']
    assert all(r['source_ids'] and r['verification_required'] and r['physical_action_authorized'] is False for r in a['matches'])
    assert any(r['outcome_type'] == 'risk' for r in a['matches'])
    json.dumps(a, allow_nan=False)


def test_reconciliation_does_not_mutate_agent_context():
    state = with_normalization({'permeate_flow_direction': 'down'})
    original = deepcopy(state.diagnostic_context)
    bundle = build_runtime_evidence_bundle(state, vocabulary_path=VOCAB)
    reconciliation = reconcile_rule_evidence(bundle, state)
    a = build_activation(_engine(), bundle, reconciliation, VOCAB)
    assert a['conflicts']
    assert state.diagnostic_context == original


def test_public_api_rejects_security_evidence_and_routes_valid_context(monkeypatch):
    pytest.importorskip('mcp')
    from fastapi.testclient import TestClient
    import web_app
    client = TestClient(web_app.app)
    fields = client.get('/api/evidence-schema').json()['fields']
    assert len(fields) == 82
    invalid = client.post('/api/investigate', json={'dataset': 'normal_operation.csv', 'user_request': 'Investigate plant', 'diagnostic_context': {'approval_present': True}})
    assert invalid.status_code == 422
    blocked = client.post('/api/agent', json={'message': 'Open the feed valve', 'dataset': 'normal_operation.csv', 'diagnostic_context': {'metal_oxide_evidence': True}})
    assert blocked.json()['route'] == 'safety_block'
    seen = {}
    def fake(payload):
        seen.update(payload.diagnostic_context)
        return {'task_id': 'test', 'diagnosis': {}, 'dataset': {}}
    monkeypatch.setattr(web_app, 'investigate', fake)
    response = client.post('/api/agent', json={'message': 'Explain these observations', 'task_id': 'old', 'dataset': 'normal_operation.csv', 'diagnostic_context': {'sdi_elevated': True}})
    assert response.status_code == 200 and response.json()['route'] == 'investigation'
    assert seen == {'sdi_elevated': True}


def test_runtime_web_bridge_passes_context_only_after_validation():
    pytest.importorskip('mcp')
    from web_app import _call_runtime
    class Runtime:
        def run(self, *, user_request, plant_id, task_id, diagnostic_context=None):
            return {'context': diagnostic_context}
    result = _call_runtime(Runtime(), request='Investigate', plant_id='P1', task_id='T1', diagnostic_context={'sdi_elevated': True})
    assert result['context'] == {'sdi_elevated': True}
    with pytest.raises(EvidenceAdapterError):
        _call_runtime(Runtime(), request='Investigate', plant_id='P1', task_id='T1', diagnostic_context={'approval_present': True})
