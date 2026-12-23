import csv
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.agent.state import AgentState
from src.tools.early_warning import analyze_early_warnings, early_warning_summary
from src.tools.anomaly_detection import detect_operational_anomalies, detect_anomalies_from_state
from src.tools.normalization import normalize_ro_performance
from src.tools.reporting import build_incident_report
from src.tools.validation import validate_sensor_records

ROOT = Path(__file__).resolve().parents[1] / 'data'
START = datetime(2026, 12, 2, tzinfo=timezone.utc)


def rows(values):
    return [dict(timestamp=(START+timedelta(minutes=5*i)).isoformat(), feed_flow=200,
                 permeate_flow=v, feed_pressure=60, concentrate_pressure=58,
                 feed_tds=35000, permeate_tds=350, specific_energy_consumption=3.2)
            for i,v in enumerate(values)]


def read_case(name):
    with (ROOT/name).open(encoding='utf-8') as f:
        raw=list(csv.DictReader(f))
    return validate_sensor_records(raw)['records']


def flow(result):
    return result['metrics']['permeate_flow']


def screen(values, **kwargs):
    return analyze_early_warnings(rows(values), **kwargs)


@pytest.mark.parametrize('n',[0,1,2,5,7])
def test_short_data_is_unavailable(n):
    r=screen([100]*n); assert r['status']=='unavailable' and not r['active_metrics']


def test_stable_data_has_no_alert():
    r=screen([100]*12); assert flow(r)['status']=='below_threshold'; assert r['active_metrics']==[]


def test_gradual_drift_detects_crossing_and_confirmation():
    values=[100]*5+[99,98,97,96,95,94,93,92,91,90,89,88]
    r=screen(values); e=flow(r)['current_event']
    assert flow(r)['status']=='alert' and e['pattern']=='sustained_drift'
    assert e['start_timestamp']==rows(values)[9]['timestamp']
    assert e['confirmed_timestamp']==rows(values)[11]['timestamp']
    assert e['severity']=='critical' and e['observations']==8


def test_abrupt_change_is_confirmed_after_three_observations():
    r=screen([100]*5+[88]*3); e=flow(r)['current_event']
    assert e['pattern']=='abrupt' and e['severity']=='critical'
    assert e['confirmed_timestamp']==rows([100]*8)[7]['timestamp']


def test_single_spike_is_transient_not_confirmed():
    r=screen([100]*5+[70]+[100]*3)
    assert flow(r)['transient_episode_count']==1 and flow(r)['episode_count']==0
    assert not flow(r)['current_alert']


def test_two_current_crossings_are_pending():
    r=screen([100]*6+[89]*2)
    assert flow(r)['status']=='pending' and 'permeate_flow' in r['review_metrics'] and not flow(r)['current_alert']


def test_recovered_episode_not_missed_by_temporal_screening():
    r=detect_operational_anomalies(rows([100]*5+[88]*4+[100]*5))
    assert r['anomaly_detected'] is False
    m=flow(r['early_warning']); assert m['episode_count']==1 and not m['current_alert']
    assert m['recent_events'][0]['end_reason']=='returned_below_threshold'


def test_missing_reading_breaks_streak():
    r=screen([100]*5+[88,88,None,88,88]); assert flow(r)['status']=='pending'
    assert flow(r)['current_event']['observations']==2
    assert flow(r)['series'][7]['deterioration_pct'] is None


def test_missing_latest_does_not_report_stale_alert():
    r=screen([100]*5+[88]*3+[None]); m=flow(r)
    assert m['status']=='unavailable' and m['latest_change_pct'] is None and not m['current_alert']
    assert m['recent_events'][0]['end_reason']=='missing_measurement'


def test_large_gap_breaks_streak_and_onset_unknown():
    raw=rows([100]*5+[88]*4)
    for i in range(7,9): raw[i]['timestamp']=(START+timedelta(minutes=5*i+120)).isoformat()
    m=flow(analyze_early_warnings(raw)); assert m['status']=='pending'
    assert m['current_event']['pattern']=='unknown_onset' and m['current_event']['observations']==2
    assert m['series'][7]['gap_before']


def test_episode_closed_by_gap_not_marked_recovered():
    raw=rows([100]*5+[88]*3+[100]*2)
    for i in range(8,10): raw[i]['timestamp']=(START+timedelta(minutes=5*i+120)).isoformat()
    m=flow(analyze_early_warnings(raw)); assert m['recent_events'][0]['end_reason']=='sampling_gap'


@pytest.mark.parametrize('bad',['duplicate','descending','naive','invalid'])
def test_invalid_time_order_fails_closed(bad):
    raw=rows([100]*10)
    raw[6]['timestamp']={'duplicate':raw[5]['timestamp'],'descending':raw[4]['timestamp'],'naive':'2026-12-02T00:30:00','invalid':'nope'}[bad]
    assert analyze_early_warnings(raw)['status']=='unavailable'


def test_reference_gap_is_rejected():
    raw=rows([100]*10)
    for i in range(3,10): raw[i]['timestamp']=(START+timedelta(minutes=5*i+120)).isoformat()
    assert analyze_early_warnings(raw)['status']=='unavailable'


@pytest.mark.parametrize('baseline',[[100,100,80,100,100],[0]*5,[100,100,None,100,100]])
def test_unstable_or_missing_reference_is_not_invented(baseline):
    m=flow(screen(baseline+[90]*4)); assert m['status']=='unavailable' and m['baseline'] is None


def test_thresholds_configurable_and_relative():
    r=screen([100]*5+[94]*3,warning_threshold_pct=7,critical_threshold_pct=12)
    assert flow(r)['status']=='below_threshold'


@pytest.mark.parametrize('w,c',[(0,10),(10,5),(5,5),(float('nan'),10),(5,float('inf'))])
def test_invalid_thresholds_are_json_safe(w,c):
    r=screen([100]*10,warning_threshold_pct=w,critical_threshold_pct=c)
    assert r['status']=='unavailable'; json.dumps(r,allow_nan=False)


def test_critical_requires_three_critical_readings():
    m=flow(screen([100]*5+[94,94,87])); assert m['current_event']['severity']=='warning'


def test_legacy_direction_still_separate():
    r=detect_operational_anomalies(rows([100]*5+[90]*3)); assert r['method']=='baseline_relative_change'
    assert r['anomaly_detected'] and r['early_warning']['physical_action_authorized'] is False


def test_salt_passage_increase_detected_without_rejection_threshold():
    raw=rows([100]*8)
    for row in raw[5:]: row['permeate_tds']=420
    r=detect_operational_anomalies(raw); assert r['anomaly_detected'] is False
    assert r['early_warning']['metrics']['salt_passage_pct']['status']=='alert'


def test_cooccurrence_is_observed_without_causal_claim():
    raw=rows([100]*5+[90]*3)
    for row in raw[5:]: row['concentrate_pressure']=57
    r=analyze_early_warnings(raw); assert 'pressure_drop' in r['cooccurring_raw_metrics']
    assert 'permeate_flow' in r['cooccurring_raw_metrics']


def test_explicit_sec_alias_supported_and_conflict_withheld():
    raw=rows([100]*8)
    for i,row in enumerate(raw): row['specific_energy_kwh_m3']=row.pop('specific_energy_consumption') if i<5 else 4; row.pop('specific_energy_consumption',None)
    assert analyze_early_warnings(raw)['metrics']['specific_energy_consumption']['current_alert']
    raw[-1]['specific_energy_consumption']=3
    assert analyze_early_warnings(raw)['metrics']['specific_energy_consumption']['status']=='unavailable'


def test_invalid_physical_ratios_withheld():
    raw=rows([100]*8); raw[-1]['feed_flow']=10; raw[-1]['permeate_tds']=40000; raw[-1]['concentrate_pressure']=61
    m=analyze_early_warnings(raw)['metrics']
    assert all(m[k]['status']=='unavailable' for k in ('permeate_flow','recovery_rate_pct','salt_passage_pct','pressure_drop'))


def test_nonfinite_and_extreme_inputs_json_safe():
    raw=rows([100]*8); raw[-1]['permeate_flow']=float('nan'); raw[-1]['specific_energy_consumption']=1e308
    r=analyze_early_warnings(raw); assert flow(r)['status']=='unavailable'; json.dumps(r,allow_nan=False)


def test_cooling_only_is_distinguished_by_normalization():
    r=analyze_early_warnings(read_case('normalization_cooling_only_synthetic.csv'))
    assert r['normalization_comparison']=='raw_flow_alert_not_supported_by_normalized_flow'
    assert r['metrics']['normalized_permeate_flow']['status']=='below_threshold'
    assert r['reference_kind']=='declared'


def test_true_decline_is_supported_by_normalization():
    r=analyze_early_warnings(read_case('normalization_true_decline_synthetic.csv'))
    assert r['metrics']['normalized_permeate_flow']['current_alert']
    assert r['metrics']['normalized_permeate_flow']['latest_deterioration_pct']==pytest.approx(15,abs=1e-3)


def test_invalid_normalized_latest_not_substituted():
    raw=read_case('normalization_true_decline_synthetic.csv'); raw[-1]['temperature']=100
    r=analyze_early_warnings(raw); assert r['metrics']['normalized_permeate_flow']['status']=='unavailable'
    assert r['normalization_comparison']=='unavailable'


def test_normalization_default_preview_stays_bounded():
    raw=read_case('normalization_true_decline_synthetic.csv'); r=normalize_ro_performance(raw)
    assert 'reference_series' not in r and 'normalized_salt_passage_pct' in r['series'][-1]
    detailed=normalize_ro_performance(raw,series_limit=2048,include_reference_series=True)
    assert len(detailed['reference_series']['normalized_permeate_flow_m3_h'])==r['reference_count']


def test_scan_is_bounded_and_reference_not_shifted():
    r=screen([100]*5+[88]*2050)
    assert r['scanned_count']==2048 and r['history_truncated']
    assert flow(r)['baseline']==100 and flow(r)['current_event']['pattern']=='unknown_onset'
    assert len(flow(r)['series'])==90


def test_append_future_does_not_change_confirmation():
    before=flow(screen([100]*5+[88]*3))['current_event']['confirmed_timestamp']
    after=flow(screen([100]*5+[88]*7))['current_event']['confirmed_timestamp']
    assert before==after


def test_inputs_not_mutated():
    raw=rows([100]*5+[88]*3); copy=deepcopy(raw); analyze_early_warnings(raw); assert raw==copy


def test_agent_tool_uses_new_screening():
    state=AgentState(task_id='t',user_request='Investigate performance')
    state.add_observation('validate_sensor_data',dict(success=True,records=rows([100]*5+[88]*3)))
    assert detect_anomalies_from_state(state)['early_warning']['active_metrics']


def test_report_adds_temporal_summary_without_fault_claim():
    state=AgentState(task_id='t',user_request='Investigate performance')
    anomaly=detect_operational_anomalies(rows([100]*5+[88]*3))
    state.add_observation('detect_anomalies',anomaly)
    state.add_observation('diagnose_issue',dict(success=True,conclusion='Review operating evidence.',diagnosis_status='no_actionable_anomaly'))
    report=build_incident_report(state)['report']; assert 'not confirmed faults' in report['executive_summary']
    assert report['evidence']['anomaly_analysis']['early_warning']['physical_action_authorized'] is False


def test_historical_summary_distinguishes_episode_from_current_alert():
    r=screen([100]*5+[88]*3+[100]*5); assert 'Previously sustained episodes' in early_warning_summary(r)


def test_adaptive_planner_retains_context_when_early_signal_exists():
    from tests.test_adaptive_planner import diagnosed, planner, FakeReasoner
    from src.agent.planner import AgentAction as A
    s=diagnosed(normal=True); model=FakeReasoner()
    s.observations[2]['content']['early_warning']={'review_metrics':['salt_passage_pct']}
    assert planner(model).next_action(s).action==A.SEARCH_MEMORY


@pytest.mark.parametrize('filename,active,transient,episodes',[
    ('early_warning_gradual_synthetic.csv',True,0,1),
    ('early_warning_recovered_synthetic.csv',False,0,1),
    ('early_warning_transient_synthetic.csv',False,1,0),
])
def test_reproducible_synthetic_cases(filename,active,transient,episodes):
    m=flow(analyze_early_warnings(read_case(filename)))
    assert m['current_alert']==active and m['transient_episode_count']==transient and m['episode_count']==episodes


def test_api_dataset_screening_matches_agent_tool():
    pytest.importorskip('mcp')
    from web_app import dataset_summary
    name='early_warning_recovered_synthetic.csv'
    response=dataset_summary(name)
    expected=detect_operational_anomalies(read_case(name))['early_warning']
    assert response['early_warning']==expected
    json.dumps(response,allow_nan=False)
