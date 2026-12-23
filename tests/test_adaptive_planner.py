from pathlib import Path
from types import SimpleNamespace

import pytest

from src.agent.adaptive_planner import AdaptivePlanner, knowledge_query
from src.agent.loop import AgentLoop
from src.agent.planner import AgentAction as A
from src.agent.state import AgentState, TerminationReason as T
from src.knowledge.diagnostic_engine import SourceGroundedDiagnosticEngine
from src.knowledge.runtime_grounding import make_source_grounded_diagnosis
from src.llm.gemini_reasoner import GeminiReasoner
from src.memory.sqlite_memory import IncidentMemory, make_search_incident_memory
from src.safety.permissions import make_permission_guard
from src.tools.anomaly_detection import make_detect_anomalies
from src.tools.diagnosis import make_diagnose_issue
from src.tools.kpi_tools import make_calculate_plant_kpis
from src.tools.reporting import make_generate_incident_report
from src.tools.validation import make_validate_sensor_data


def state(request='Investigate RO performance'):
    return AgentState(task_id='adaptive-test', user_request=request)


def add(s, action, **content):
    s.add_observation(action.value, dict(success=True, **content))


def diagnosed(normal=False, request='Investigate RO performance'):
    s = state(request)
    add(s, A.VALIDATE_DATA)
    add(s, A.CALCULATE_KPIS)
    add(s, A.DETECT_ANOMALIES, anomaly_detected=not normal)
    add(s, A.DIAGNOSE, diagnosis_status='no_actionable_anomaly' if normal else 'hypothesis_generated',
        primary_hypothesis=None if normal else {'id': 'biofouling'})
    return s


class FakeReasoner:
    def __init__(self, selected=A.SEARCH_MEMORY.value, error=False):
        self.selected = selected
        self.error = error
        self.calls = []

    def choose_action(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise RuntimeError('offline')
        return SimpleNamespace(selected_action=self.selected, usage={'input_tokens': 10})


def planner(reasoner, meter=lambda *_: None, guard=lambda *_: True):
    return AdaptivePlanner(reasoner=reasoner, usage_recorder=meter, budget_guard=guard)


def test_prerequisites_cannot_be_skipped_by_model():
    model = FakeReasoner('control_pump')
    p = planner(model)
    s = state()
    for a in (A.VALIDATE_DATA, A.CALCULATE_KPIS, A.DETECT_ANOMALIES, A.DIAGNOSE):
        assert p.next_action(s).action == a
        add(s, a)
    assert not model.calls


def test_model_changes_context_order_and_records_usage():
    model = FakeReasoner()
    charged = []
    p = planner(model, meter=lambda s, usage: charged.append(usage))
    s = diagnosed()
    d = p.next_action(s)
    assert d.action == A.SEARCH_MEMORY
    assert 'model-selected' in d.reason
    assert charged == [{'input_tokens': 10}]
    assert set(model.calls[0]['eligible_actions']) == {A.SEARCH_MEMORY.value, A.SEARCH_KNOWLEDGE.value}
    add(s, A.SEARCH_MEMORY)
    assert p.next_action(s).action == A.SEARCH_KNOWLEDGE
    assert len(model.calls) == 1


@pytest.mark.parametrize('bad', ['control_pump', 'final_answer', 'save_incident', None, 'validate_sensor_data'])
def test_ineligible_model_action_is_rejected_and_metered(bad):
    charged = []
    p = planner(FakeReasoner(bad), meter=lambda s, usage: charged.append(usage))
    d = p.next_action(diagnosed())
    assert d.action == A.SEARCH_KNOWLEDGE
    assert 'invalid-choice fallback' in d.reason
    assert charged


def test_provider_failure_falls_back():
    assert 'provider fallback' in planner(FakeReasoner(error=True)).next_action(diagnosed()).reason


def test_preflight_budget_skips_optional_model_call():
    model = FakeReasoner()
    d = planner(model, guard=lambda *_: False).next_action(diagnosed())
    assert d.action == A.SEARCH_KNOWLEDGE
    assert not model.calls


def test_model_cost_exhaustion_stops_before_tool_call():
    def meter(s, _):
        s.cumulative_cost_usd = s.budget_cap_usd
    d = planner(FakeReasoner(), meter=meter).next_action(diagnosed())
    assert d.action == A.STOP and d.termination_reason == T.BUDGET_LIMIT_REACHED


def test_metering_failure_stops():
    def meter(*_):
        raise ValueError('invalid usage')
    d = planner(FakeReasoner(), meter=meter).next_action(diagnosed())
    assert d.action == A.STOP and d.termination_reason == T.NON_RECOVERABLE_ERROR


@pytest.mark.parametrize('field', ['max_turns', 'max_tool_calls', 'budget_cap_usd'])
def test_hard_limits_precede_model(field):
    s = diagnosed()
    setattr(s, field, 0)
    model = FakeReasoner()
    assert planner(model).next_action(s).action == A.STOP
    assert not model.calls


def test_recovery_retries_same_tool_without_model_call():
    s = diagnosed()
    s.recovery_attempts[A.SEARCH_MEMORY.value] = 1
    model = FakeReasoner()
    assert planner(model).next_action(s).action == A.SEARCH_MEMORY
    assert not model.calls


def test_normal_path_skips_unneeded_memory_but_not_explicit_history():
    p = AdaptivePlanner()
    s = diagnosed(normal=True)
    assert p.next_action(s).action == A.SEARCH_KNOWLEDGE
    add(s, A.SEARCH_KNOWLEDGE, match_count=2)
    assert p.next_action(s).action == A.GENERATE_REPORT
    historical = diagnosed(normal=True, request='Check historical incidents')
    add(historical, A.SEARCH_KNOWLEDGE, match_count=2)
    assert p.next_action(historical).action == A.SEARCH_MEMORY


def test_bounded_replan_when_targeted_search_returns_no_matches():
    p = AdaptivePlanner()
    s = diagnosed()
    assert knowledge_query(s) == ('biofouling', 'hypothesis_targeted')
    add(s, A.SEARCH_KNOWLEDGE, match_count=0)
    add(s, A.SEARCH_MEMORY)
    d = p.next_action(s)
    assert d.action == A.SEARCH_KNOWLEDGE and 'Replan' in d.reason
    assert knowledge_query(s)[1] == 'broadened'
    add(s, A.SEARCH_KNOWLEDGE, match_count=0)
    d = p.next_action(s)
    assert d.action == A.GENERATE_REPORT and 'evidence gap' in d.reason


def test_replan_respects_report_budget():
    s = diagnosed()
    add(s, A.SEARCH_KNOWLEDGE, match_count=0)
    add(s, A.SEARCH_MEMORY)
    s.turn_count = s.max_turns - 2
    assert AdaptivePlanner().next_action(s).action == A.GENERATE_REPORT


def test_insufficient_diagnosis_cannot_be_overridden():
    s = diagnosed()
    s.observations[-1]['content']['insufficient_evidence'] = True
    assert AdaptivePlanner().next_action(s).termination_reason == T.INSUFFICIENT_EVIDENCE


@pytest.mark.parametrize('payload, selected', [('{"selected_action":"search_incident_memory"}', 'search_incident_memory'), ('not-json', None), ('{"selected_action":"control_pump"}', 'control_pump')])
def test_gemini_choice_schema_usage_and_no_raw_rows(payload, selected):
    calls = []
    def generate(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(text=payload, usage_metadata={'prompt_token_count': 12, 'candidates_token_count': 4})
    reasoner = GeminiReasoner(client=SimpleNamespace(models=SimpleNamespace(generate_content=generate)))
    s = diagnosed()
    s.user_request = 'SECRET_REQUEST'
    s.last_error = 'SECRET_ERROR'
    s.observations[0]['content']['records'] = [{'secret': 'RAW_SENSOR_ROW'}]
    result = reasoner.choose_action(state=s, eligible_actions=[A.SEARCH_KNOWLEDGE.value, A.SEARCH_MEMORY.value])
    assert result.selected_action == selected
    assert result.usage['input_tokens'] == 12
    assert 'SECRET' not in calls[0]['contents'] and 'RAW_SENSOR_ROW' not in calls[0]['contents']
    schema = calls[0]['config']['response_schema']
    assert set(schema['properties']['selected_action']['enum']) == {A.SEARCH_KNOWLEDGE.value, A.SEARCH_MEMORY.value}


def test_gemini_rejects_ineligible_candidate_set_before_call():
    reasoner = GeminiReasoner(client=object())
    with pytest.raises(ValueError):
        reasoner.choose_action(state=diagnosed(), eligible_actions=[A.SEARCH_KNOWLEDGE.value, 'control_pump'])


def run_scenario(dataset, tmp_path, *, no_matches=False):
    root = Path('knowledge')
    engine = SourceGroundedDiagnosticEngine.from_files(rules_path=root/'diagnostic_rules.json', library_path=root/'case_library.json', registry_path=root/'source_registry.json')
    queries = []
    def retrieval(s):
        query, strategy = knowledge_query(s)
        queries.append(query)
        return {'success': True, 'match_count': 0 if no_matches and len(queries) == 1 else 1,
                'matches': [], 'retrieval_strategy': strategy, 'retrieval_query': query}
    tools = {
        A.VALIDATE_DATA.value: make_validate_sensor_data(dataset),
        A.CALCULATE_KPIS.value: make_calculate_plant_kpis(),
        A.DETECT_ANOMALIES.value: make_detect_anomalies(),
        A.DIAGNOSE.value: make_source_grounded_diagnosis(base_tool=make_diagnose_issue(), engine=engine, vocabulary_path=root/'evidence_vocabulary.json'),
        A.SEARCH_KNOWLEDGE.value: retrieval,
        A.SEARCH_MEMORY.value: make_search_incident_memory(IncidentMemory(tmp_path/'test.db')),
        A.GENERATE_REPORT.value: make_generate_incident_report(),
    }
    result = AgentLoop(tools={key: make_permission_guard(key, tool) for key, tool in tools.items()}, planner=AdaptivePlanner()).run(state())
    return result, queries


def test_real_analytical_tools_on_synthetic_normal_dataset(tmp_path):
    s, queries = run_scenario('normal_operation.csv', tmp_path)
    assert s.termination_reason == T.FINAL_ANSWER
    assert s.tool_call_count == 6 and len(queries) == 1
    assert A.SEARCH_MEMORY.value not in [o['source'] for o in s.observations]
    assert s.observations[-1]['content']['report']['planning']['historical_context_retrieved'] is False


def test_real_analytical_tools_on_synthetic_fault_and_replan(tmp_path):
    s, queries = run_scenario('biofouling.csv', tmp_path, no_matches=True)
    assert s.termination_reason == T.FINAL_ANSWER
    assert s.tool_call_count == 8 and len(queries) == 2 and queries[0] != queries[1]
    report = s.observations[-1]['content']['report']
    assert report['primary_hypothesis']['id'] == 'biofouling'
    assert report['planning']['knowledge_attempts'][0]['match_count'] == 0
    assert report['planning']['knowledge_attempts'][1]['match_count'] == 1
    assert report['planning']['historical_context_retrieved'] is True
    assert any('Replan' in e['decision_summary'] for e in s.react_trace)


def test_ambiguous_scenario_stops_without_fabricated_report(tmp_path):
    s, queries = run_scenario('unclassified_abnormal.csv', tmp_path)
    assert s.termination_reason == T.INSUFFICIENT_EVIDENCE
    assert not queries
    assert s.observations[-1]['source'] == A.DIAGNOSE.value
    assert s.observations[-1]['content']['primary_hypothesis'] is None
    assert A.GENERATE_REPORT.value not in [o['source'] for o in s.observations]
