"""Reproduce differential review on synthetic cases, without MCP or an LLM.
Run from the project root: python -m scripts.evaluate_root_cause
"""
import csv
import json
from pathlib import Path

from src.agent.state import AgentState
from src.knowledge.diagnostic_engine import SourceGroundedDiagnosticEngine
from src.knowledge.runtime_grounding import apply_source_grounding
from src.tools.anomaly_detection import detect_operational_anomalies
from src.tools.diagnosis import diagnose_operational_issue
from src.tools.kpi_tools import calculate_plant_kpis
from src.tools.validation import validate_sensor_records

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / 'knowledge'


def evaluate(filename, context):
    engine = SourceGroundedDiagnosticEngine.from_files(rules_path=KNOWLEDGE/'diagnostic_rules.json',
        library_path=KNOWLEDGE/'case_library.json', registry_path=KNOWLEDGE/'source_registry.json')
    with (ROOT/'data'/filename).open(encoding='utf-8', newline='') as stream:
        validation = validate_sensor_records(list(csv.DictReader(stream)))
    if validation.get('success') is not True:
        raise RuntimeError('Synthetic dataset failed validation')
    rows = validation['records']
    kpis = calculate_plant_kpis(rows)
    anomalies = detect_operational_anomalies(rows)
    state = AgentState(task_id='synthetic-review', user_request='Investigate RO performance', diagnostic_context=context)
    state.add_observation('validate_sensor_data', validation)
    state.add_observation('calculate_plant_kpis', kpis)
    state.add_observation('detect_anomalies', anomalies)
    result = apply_source_grounding(state=state, diagnosis_result=diagnose_operational_issue(anomalies),
        engine=engine, vocabulary_path=KNOWLEDGE/'evidence_vocabulary.json')['root_cause_comparison']
    return {'dataset': filename, 'synthetic_operator_observations': context, 'status': result['status'],
            'initial_pattern': result['legacy_primary_label'], 'initial_pattern_status': result['initial_pattern_status'],
            'supported_labels': [h['label'] for h in result['hypotheses'] if h['status']=='rule_supported'],
            'conflicting_fields': result['conflicting_fields'], 'normalization_caution': result['normalization_caution'],
            'first_checks': [c['field'] for c in result['next_checks'][:5]], 'physical_action_authorized': False}


def main():
    contexts = [
        ('normalization_cooling_only_synthetic.csv', {}),
        ('normalization_true_decline_synthetic.csv', {'metal_oxide_evidence':True}),
        ('normalization_true_decline_synthetic.csv', {'metal_oxide_evidence':True,'permeate_flow_direction':'up'}),
        ('biofouling.csv', {'permeate_flow_direction':'down','pressure_drop_direction':'up',
            'bio_evidence':True,'particulate_evidence':True,'biofouling_stage':'advanced'}),
    ]
    print(json.dumps([evaluate(*item) for item in contexts],indent=2,allow_nan=False))


if __name__=='__main__':
    main()
