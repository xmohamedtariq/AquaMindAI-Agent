"""Focused unit tests closing remaining partial branches across src/."""

from __future__ import annotations

from pathlib import Path

from src.agent.hybrid_planner import HybridPlanner
from src.agent.planner import AgentAction
from src.agent.runtime import AquaMindRuntime, RuntimeConfig
from src.agent.state import AgentState
from src.knowledge.diagnostic_engine import SourceGroundedDiagnosticEngine
from src.knowledge.runtime_grounding import apply_source_grounding
from src.llm.gemini_reasoner import GeminiReasoner
from src.safety.injection_guard import inspect_input
from src.tools.forecasting import _extract_series
from src.tools.lab_report import _build_forecast_rows, _compute_esg_values, _flow_chart_svg
from src.tools.soft_sensors import _pick


def test_forecasting_and_soft_sensors_non_numeric_fallback() -> None:
    assert _extract_series([{"flow": "bad"}, {"flow": 10.0}], ("flow",)) == [10.0]
    assert _pick({"feed_pressure_bar": "bad", "pressure": 52.0}, ("feed_pressure_bar", "pressure"), 0.0) == 52.0


def test_injection_guard_semantic_classifier_non_dict_and_benign() -> None:
    r_none = inspect_input("normal RO question", semantic_classifier=lambda _t: None)
    assert r_none.safe is True
    r_benign = inspect_input(
        "normal RO question",
        semantic_classifier=lambda _t: {"prompt_injection_detected": False, "physical_control_detected": False},
    )
    assert r_benign.safe is True


def test_gemini_reasoner_choose_action_empty_and_non_dict_json() -> None:
    class _FakeUsage:
        prompt_token_count = 1
        candidates_token_count = 1
        thoughts_token_count = 0
        cached_content_token_count = 0

    class _FakeResp:
        def __init__(self, text: object) -> None:
            self.text = text
            self.usage_metadata = _FakeUsage()

    class _FakeModels:
        def __init__(self, text: object) -> None:
            self._text = text

        def generate_content(self, **_kwargs):
            return _FakeResp(self._text)

    class _FakeClient:
        def __init__(self, text: object) -> None:
            self.models = _FakeModels(text)

    st = AgentState(task_id="t0", user_request="check plant", plant_id="P1")
    reasoner_empty = GeminiReasoner(client=_FakeClient(""))
    res_empty = reasoner_empty.choose_action(state=st, eligible_actions=["search_operational_knowledge"])
    assert res_empty.selected_action is None

    reasoner_list = GeminiReasoner(client=_FakeClient('["not-a-dict"]'))
    res_list = reasoner_list.choose_action(state=st, eligible_actions=["search_operational_knowledge"])
    assert res_list.selected_action is None


def test_lab_report_partial_branches() -> None:
    # _flow_chart_svg with rows missing permeate_flow_m3_h and/or normalized flow
    svg = _flow_chart_svg(
        {
            "normalization": {
                "series": [
                    {"permeate_flow_m3_h": None, "normalized_permeate_flow_m3_h": None},
                    {"permeate_flow_m3_h": 100.0, "normalized_permeate_flow_m3_h": 98.0},
                ]
            }
        },
        {"chart_empty": "empty"},
    )
    assert "<svg" in svg

    # _build_forecast_rows with non-dict/non-list domains
    html = _build_forecast_rows(
        {"domains": "unexpected"},
        {},
        "en",
        {"risk_low": "Low", "risk_med": "Med", "risk_high": "High", "risk_na": "N/A"},
    )
    assert isinstance(html, str)

    # _compute_esg_values with empty carbon_esg dict falling through to roi_estimate
    kwh, co2, _factor = _compute_esg_values(
        {"roi_estimate": {"assumptions": {"annual_production_m3": 1000.0, "excess_sec_kwh_per_m3": 0.1}}},
        {"note": "no metrics"},
    )
    assert kwh == 100.0
    assert co2 is not None and co2 > 0.0


def test_hybrid_planner_remaining_with_diagnose_and_report() -> None:
    planner = HybridPlanner(reasoner=None, usage_recorder=lambda *_a, **_kw: None)
    state = AgentState(task_id="t1", user_request="check plant", plant_id="P1")
    state.add_observation("validate_sensor_data", {"status": "ok"})
    state.add_observation("calculate_plant_kpis", {"status": "ok"})
    state.add_observation("detect_anomalies", {"status": "ok"})
    state.add_observation(AgentAction.DIAGNOSE.value, {"status": "ok"})
    allowed = planner._allowed_next_actions(state)
    assert AgentAction.GENERATE_REPORT.value in allowed


def test_runtime_adaptive_planning_without_llm(tmp_path) -> None:
    cfg = RuntimeConfig(dataset_path=tmp_path / "missing.csv", adaptive_planning=True, llm_enabled=False)
    rt = AquaMindRuntime(config=cfg)
    planner = rt._build_planner(reasoner=None)
    assert planner is not None


def test_runtime_grounding_non_dict_normalization() -> None:
    root = Path(__file__).resolve().parents[1]
    engine = SourceGroundedDiagnosticEngine.from_files(
        library_path=root / "knowledge" / "case_library.json",
        registry_path=root / "knowledge" / "source_registry.json",
        rules_path=root / "knowledge" / "diagnostic_rules.json",
    )
    state = AgentState(task_id="t2", user_request="check", plant_id="P1")
    state.add_observation("calculate_plant_kpis", {"normalization": "not-a-dict"})
    state.add_observation("validate_sensor_data", {"sensor_health": {"healthy": True}})
    updated = apply_source_grounding(
        state=state,
        diagnosis_result={"conclusion": "base"},
        engine=engine,
        vocabulary_path=root / "knowledge" / "evidence_vocabulary.json",
    )
    assert "base" in updated["conclusion"]


def test_runtime_grounding_non_dict_normalization_false_branch() -> None:
    root = Path(__file__).resolve().parents[1]
    engine = SourceGroundedDiagnosticEngine.from_files(
        library_path=root / "knowledge" / "case_library.json",
        registry_path=root / "knowledge" / "source_registry.json",
        rules_path=root / "knowledge" / "diagnostic_rules.json",
    )
    state = AgentState(task_id="t3", user_request="check", plant_id="P1")
    state.observations.append({"source": "calculate_plant_kpis", "content": {"normalization": None}})
    updated = apply_source_grounding(
        state=state,
        diagnosis_result={"success": True, "conclusion": "base", "tool": "diagnose_ro_anomaly"},
        engine=engine,
        vocabulary_path=root / "knowledge" / "evidence_vocabulary.json",
    )
    assert "base" in updated["conclusion"]


def test_activation_partial_branches() -> None:
    from src.knowledge.activation import build_activation, computed_evidence

    root = Path(__file__).resolve().parents[1]
    vocab_path = root / "knowledge" / "evidence_vocabulary.json"

    # 75->91: non-dict truthy delta_pct
    s1 = AgentState(task_id="a1", user_request="check", plant_id="P1")
    s1.observations.append({
        "source": "calculate_plant_kpis",
        "content": {
            "success": True,
            "normalization": {
                "status": "available",
                "method": "filmtec_reference_screening_v1",
                "reference_count": 3,
                "record_count": 4,
                "valid_record_count": 4,
                "delta_pct": "not-a-dict",
            }
        },
    })
    facts1, _ = computed_evidence(s1)
    assert "permeate_flow_direction" not in facts1

    # 82->76 and 86->91: dict delta_pct with only one valid direction
    s2 = AgentState(task_id="a2", user_request="check", plant_id="P1")
    s2.observations.append({
        "source": "calculate_plant_kpis",
        "content": {
            "success": True,
            "normalization": {
                "status": "available",
                "method": "filmtec_reference_screening_v1",
                "reference_count": 3,
                "record_count": 4,
                "valid_record_count": 4,
                "delta_pct": {
                    "normalized_permeate_flow_m3_h": -5.0,
                    "normalized_salt_passage_pct": None,
                },
            }
        },
    })
    facts2, _ = computed_evidence(s2)
    assert "permeate_flow_direction" in facts2
    assert "normalized_metrics_available" not in facts2

    # 192->173: candidate rule whose missing fields are not in schema
    class _FakeRule:
        rule_id = "R_NO_Q"
        case_id = "C_NO_Q"
        outcome_type = "hypothesis"
        all_of = ()
        any_of = ()

    class _FakeCase:
        case_id = "C_NO_Q"
        title = "No Questions"
        domain = "ro_fouling"
        implementation_status = "active"
        source_ids = ("SRC-1",)

    import src.knowledge.activation as act_mod
    orig_cov = act_mod._coverage
    orig_schema = act_mod.operator_evidence_schema
    try:
        act_mod._coverage = lambda _r, _f: ("missing_evidence", ["real_obs"], [["unmapped_field"]], [])
        act_mod.operator_evidence_schema = lambda _p: []
        class _FakeEngine:
            rules = [_FakeRule()]
            case_library = {"C_NO_Q": _FakeCase()}
            def match(self, _facts):
                return []
        res = build_activation(
            _FakeEngine(),  # type: ignore[arg-type]
            {"rule_evidence": {}, "evidence_provenance": {}},
            {"conflicts": [], "computed": {}, "computed_provenance": {}},
            vocab_path,
        )
        assert res["candidates"] == []
    finally:
        act_mod._coverage = orig_cov
        act_mod.operator_evidence_schema = orig_schema


def test_root_cause_duplicate_requirement_branch() -> None:
    from src.knowledge.root_cause import _checks

    dup_cond = {"field": "sdi_15", "operator": ">", "expected": 3.0, "status": "missing"}
    hypotheses = [
        {
            "label": "fouling",
            "status": "missing_evidence",
            "cases": [
                {
                    "case_id": "C1",
                    "status": "missing_evidence",
                    "groups": [
                        {"status": "unresolved", "satisfied": False, "alternatives": [dup_cond, dict(dup_cond)]}
                    ],
                }
            ],
        }
    ]
    gaps = _checks(hypotheses, set())
    assert len(gaps) == 1
    assert len(gaps[0]["requirements"]) == 1
