import csv
import json
from copy import deepcopy
from math import inf, nan
from pathlib import Path

import pytest

from src.agent.state import AgentState
from src.tools.normalization import (UNITS, normalize_ro_performance, normalization_summary,
                                     normalization_context, osmotic_pressure_bar, temperature_correction_factor)
from src.tools.kpi_tools import calculate_plant_kpis, calculate_plant_kpis_from_state
from src.tools.validation import validate_sensor_records
from src.tools.reporting import build_incident_report

DATA = Path(__file__).resolve().parents[1] / 'data'


def read_case(name='normalization_cooling_only_synthetic.csv'):
    with (DATA/name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def sample():
    return read_case()


def test_tcf_at_reference_temperature():
    assert temperature_correction_factor(25) == 1


@pytest.mark.parametrize('t,expected', [(20, .841196), (30, 1.157428), (15, .703331)])
def test_tcf_reference_values(t, expected):
    assert temperature_correction_factor(t) == pytest.approx(expected, rel=.002)


@pytest.mark.parametrize('value', [0, 46, nan, inf, None, True])
def test_tcf_rejects_outside_screening_range(value):
    with pytest.raises(ValueError):
        temperature_correction_factor(value)


def test_osmotic_pressure_low_salinity_manual_example():
    assert osmotic_pressure_bar(3671, 15) == pytest.approx(2.5, abs=.01)


def test_osmotic_pressure_high_salinity():
    assert osmotic_pressure_bar(35000,25) == pytest.approx(26.388, abs=.01)


def test_osmotic_pressure_boundary():
    assert abs(osmotic_pressure_bar(19999,25)-osmotic_pressure_bar(20000,25)) < .02


def test_cooling_only_separates_raw_and_normalized_flow():
    result=normalize_ro_performance(sample())
    assert result['status']=='available'
    assert result['delta_pct']['permeate_flow_m3_h'] < -10
    assert result['delta_pct']['normalized_permeate_flow_m3_h'] == pytest.approx(0,abs=.0001)
    assert result['latest']['normalized_permeate_flow_m3_h']==pytest.approx(45)
    assert result['latest']['flow_driving_pressure_bar']==pytest.approx(20)
    assert result['differential_pressure_comparable'] is False
    assert normalization_context(result)['comparison']=='raw_decline_not_supported_after_normalization'


def test_true_decline_remains_after_correction():
    result=normalize_ro_performance(read_case('normalization_true_decline_synthetic.csv'))
    assert result['status']=='available'
    assert result['delta_pct']['normalized_permeate_flow_m3_h']==pytest.approx(-15,abs=.0001)
    assert result['latest']['normalized_permeate_flow_m3_h']==pytest.approx(38.25)
    assert normalization_context(result)['comparison']=='consistent_or_inconclusive'


def test_pressure_change_correction():
    rows=sample()[:3]
    extra=deepcopy(rows[-1]); extra['timestamp']='2026-12-01T00:15:00+00:00'; extra['normalization_reference']=0
    for key in ('feed_pressure','concentrate_pressure'): extra[key]=float(extra[key])+5
    for key in ('permeate_flow','feed_flow','concentrate_flow'): extra[key]=float(extra[key])*1.25
    result=normalize_ro_performance(rows+[extra])
    assert result['delta_pct']['normalized_permeate_flow_m3_h']==pytest.approx(0,abs=.0001)


def test_salt_passage_normalization_identity_at_reference():
    rows=sample()[:3]
    extra=deepcopy(rows[-1]); extra['timestamp']='2026-12-01T00:15:00+00:00'; extra['normalization_reference']=0
    result=normalize_ro_performance(rows+[extra])
    assert result['latest']['normalized_salt_passage_pct']==1
    assert result['latest']['normalized_permeate_tds_mg_l']==350
    assert result['differential_pressure_comparable'] is True


def test_salt_passage_correction_manual_equation():
    rows=sample()[:3]
    extra=deepcopy(rows[-1]); extra['timestamp']='2026-12-01T00:15:00+00:00'; extra['normalization_reference']=0
    extra['feed_pressure']=float(extra['feed_pressure'])+5; extra['concentrate_pressure']=float(extra['concentrate_pressure'])+5
    result=normalize_ro_performance(rows+[extra]); p=result['latest']; ref=result['reference_conditions']
    assert p['normalized_permeate_tds_mg_l']==pytest.approx(350*(p['net_driving_pressure_bar']/ref['net_driving_pressure_bar']),abs=.0001)


def test_missing_column_refuses_legacy_units():
    result=normalize_ro_performance([{'timestamp':'2026-01-01T00:00:00Z','feed_pressure':60}])
    assert result['status']=='unavailable' and 'normalization_units' in result['missing_fields']
    assert result['latest'] is None


def test_empty_records():
    assert normalize_ro_performance([])['status']=='unavailable'


@pytest.mark.parametrize('key,value', [('temperature',None),('permeate_pressure',None),('feed_pressure',0),('feed_flow',0),('concentrate_flow',1),('feed_tds',0),('permeate_tds',40000),('normalization_units','psi;gpm;ppm;F'),('temperature',nan),('feed_pressure',inf)])
def test_invalid_latest_not_replaced_by_previous(key,value):
    rows=sample(); rows[-1][key]=value
    result=normalize_ro_performance(rows)
    assert result['status']=='partial' and result['latest'] is None
    assert result['valid_record_count']==len(rows)-1
    assert result['series'][-1]['normalized_flow_m3_h'] is None
    assert normalization_summary(result) is None
    json.dumps(result,allow_nan=False)


def test_partial_intermediate_rows():
    rows=sample(); rows[4]['temperature']=None
    result=normalize_ro_performance(rows)
    assert result['status']=='partial' and result['latest'] is not None
    assert result['series'][4]['normalized_flow_m3_h'] is None


def test_invalid_reference_fails_closed():
    rows=sample(); rows[0]['permeate_pressure']=None
    assert normalize_ro_performance(rows)['status']=='unavailable'


def test_unstable_reference_fails_closed():
    rows=sample(); rows[1]['temperature']=20
    assert 'not sufficiently stable' in normalize_ro_performance(rows)['reason']


@pytest.mark.parametrize('flags', [[0]*12,[1]*12,[1,0,1]+[0]*9,[1,1]+[0]*10,[2]*12])
def test_invalid_reference_selection(flags):
    rows=sample()
    for row,flag in zip(rows,flags): row['normalization_reference']=flag
    assert normalize_ro_performance(rows)['status']=='unavailable'


def test_duplicate_timestamp_fails_closed():
    rows=sample(); rows[1]['timestamp']=rows[0]['timestamp']
    assert normalize_ro_performance(rows)['status']=='unavailable'


def test_unsorted_timestamp_fails_closed():
    assert normalize_ro_performance(list(reversed(sample())))['status']=='unavailable'


def test_validation_and_kpi_integration():
    validated=validate_sensor_records(sample())
    assert validated['success']
    state=AgentState(task_id='norm',user_request='Analyze performance')
    state.add_observation(source='validate_sensor_data',content=validated)
    result=calculate_plant_kpis_from_state(state)
    assert result['success'] and result['normalization']['status']=='available'
    assert result['normalization']['delta_pct']['normalized_permeate_flow_m3_h']==pytest.approx(0,abs=.0001)
    assert 'calculated_recovery_rate_pct' in result['available_kpis']
    json.dumps(result,allow_nan=False)


def test_existing_kpi_works_without_normalization():
    result=calculate_plant_kpis([{'feed_flow':100,'permeate_flow':40}])
    assert result['success'] and result['normalization']['status']=='unavailable'
    assert result['kpis']['calculated_recovery_rate_pct']['latest']==40


def test_report_retains_full_normalization_evidence():
    state=AgentState(task_id='norm-report',user_request='Analyze performance')
    state.add_observation(source='calculate_plant_kpis',content=calculate_plant_kpis(sample()))
    state.add_observation(source='diagnose_issue',content={'success':True,'conclusion':'Verification required','diagnosis_status':'hypothesis'})
    report=build_incident_report(state)
    assert report['success']
    assert report['report']['evidence']['plant_kpis']['normalization']['status']=='available'
    json.dumps(report,allow_nan=False)


def test_hidden_normalized_decline_context_is_advisory():
    result={'status':'available','delta_pct':{'permeate_flow_m3_h':0,'normalized_permeate_flow_m3_h':-12}}
    context=normalization_context(result)
    assert context['comparison']=='normalized_decline_not_visible_in_raw_flow'
    assert context['verification_required'] and context['physical_action_authorized'] is False


def test_zero_salt_baseline_relative_delta_is_undefined():
    rows=sample()
    for r in rows: r['permeate_tds']=0
    result=normalize_ro_performance(rows)
    assert result['status']=='available'
    assert result['delta_pct']['normalized_salt_passage_pct'] is None


def test_result_is_deterministic_and_does_not_mutate_rows():
    rows=sample(); copy=deepcopy(rows)
    assert normalize_ro_performance(rows)==normalize_ro_performance(rows)
    assert rows==copy


def test_source_grounding_includes_normalized_context_without_overriding_rules():
    from src.knowledge.runtime_grounding import apply_source_grounding
    from tests.test_runtime_grounding import _anomaly_state, _broad_result, _engine, VOCAB
    state = _anomaly_state()
    state.add_observation('calculate_plant_kpis', calculate_plant_kpis(sample()))
    output = apply_source_grounding(state=state, diagnosis_result=_broad_result(), engine=_engine(), vocabulary_path=VOCAB)
    assert output['primary_hypothesis']['id'] == 'scaling_or_colloidal_fouling'
    assert output['normalization_context']['comparison'] == 'raw_decline_not_supported_after_normalization'
    assert 'do not infer membrane degradation from raw flow alone' in output['conclusion']
    assert output['normalization_context']['physical_action_authorized'] is False


def test_existing_safety_guard_preserved_with_normalization():
    from src.knowledge.runtime_grounding import apply_source_grounding
    from tests.test_runtime_grounding import _anomaly_state, _broad_result, _engine, VOCAB
    state = _anomaly_state(context={'temperature_shift': True, 'normalized_metrics_available': False})
    state.add_observation('calculate_plant_kpis', calculate_plant_kpis(sample()))
    output = apply_source_grounding(state=state, diagnosis_result=_broad_result(), engine=_engine(), vocabulary_path=VOCAB)
    assert output['source_grounding']['fault_diagnosis_blocked'] is True
    assert output['primary_hypothesis'] is None
    assert output['normalization_context']['verification_required'] is True


def test_fastapi_dataset_summary_matches_kpi_engine():
    pytest.importorskip('mcp')
    from web_app import dataset_summary
    name='normalization_cooling_only_synthetic.csv'
    response=dataset_summary(name)
    expected=calculate_plant_kpis(validate_sensor_records(read_case(name))['records'])['normalization']
    assert response['normalization']==expected
    assert 'metrics' in response and 'trend' in response
    json.dumps(response,allow_nan=False)


def test_fastapi_legacy_dataset_still_loads():
    pytest.importorskip('mcp')
    from web_app import dataset_summary
    response=dataset_summary('normal_operation.csv')
    assert response['normalization']['status']=='unavailable'
    assert response['metrics']['permeate_flow']['value'] is not None
