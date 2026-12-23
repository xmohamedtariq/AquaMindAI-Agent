"""Evidence-driven, bounded planning for AquaMind investigations.

The model may choose between independently eligible read-only context tools.
Mandatory prerequisites, diagnostic rules, safety, retries and finalization are
owned by deterministic policy, never by the model.
"""
from typing import Any

from src.agent.planner import AgentAction as A, PlanDecision, Planner
from src.agent.state import AgentState, TerminationReason


MANDATORY = (A.VALIDATE_DATA, A.CALCULATE_KPIS, A.DETECT_ANOMALIES, A.DIAGNOSE)
CONTEXT = (A.SEARCH_KNOWLEDGE, A.SEARCH_MEMORY)


def observations(state: AgentState, action: A) -> list[dict[str, Any]]:
    return [item['content'] for item in state.observations
            if item.get('source') == action.value
            and isinstance(item.get('content'), dict)
            and item['content'].get('success') is True]


def knowledge_query(state: AgentState) -> tuple[str, str]:
    """Use a tool-derived diagnostic label, never a model-generated query."""
    previous = observations(state, A.SEARCH_KNOWLEDGE)
    if previous:
        return 'reverse osmosis membrane performance troubleshooting verification', 'broadened'
    diagnosis = observations(state, A.DIAGNOSE)
    primary = diagnosis[-1].get('primary_hypothesis') if diagnosis else None
    label = primary.get('id') if isinstance(primary, dict) else None
    if isinstance(label, str) and label.isascii() and label.replace('_', '').isalnum() and len(label) <= 100:
        return label.replace('_', ' '), 'hypothesis_targeted'
    return 'reverse osmosis normal operation performance monitoring', 'baseline'


class AdaptivePlanner(Planner):
    """Plan again after every observation. Context cannot create a diagnosis."""

    def __init__(self, *, reasoner=None, usage_recorder=None, budget_guard=None,
                 fallback_logger=None, model='gemini-3.5-flash-lite',
                 preflight_input_tokens=6000, max_output_tokens=160):
        self.reasoner = reasoner
        self.usage_recorder = usage_recorder
        self.budget_guard = budget_guard
        self.fallback_logger = fallback_logger
        self.model = model
        self.preflight_input_tokens = preflight_input_tokens
        self.max_output_tokens = max_output_tokens

    def build_initial_plan(self, state: AgentState) -> list[str]:
        state.planning_mode = 'adaptive'
        state.plan = [a.value for a in MANDATORY]
        return state.plan

    @staticmethod
    def _record_plan(state: AgentState, action: A, reason: str, remaining=(), **kwargs):
        # Preserve execution order, including a repeated search, in the plan.
        completed = [str(o['source']) for o in state.observations if 'source' in o]
        state.plan = completed + [action.value] + [a.value for a in remaining]
        return PlanDecision(action=action, reason=reason, **kwargs)

    def _choose_context(self, state: AgentState, candidates: tuple[A, ...]) -> tuple[A, str]:
        default = candidates[0]
        if len(candidates) != 2 or self.reasoner is None:
            return default, 'policy'
        if self.usage_recorder is None or self.budget_guard is None:
            return default, 'policy'
        if not self.budget_guard(state, self.model, self.preflight_input_tokens, self.max_output_tokens):
            return default, 'budget-aware policy fallback'
        try:
            result = self.reasoner.choose_action(state=state, eligible_actions=[a.value for a in candidates])
        except Exception as exc:
            if self.fallback_logger:
                self.fallback_logger(state, exc)
            return default, 'provider fallback'
        # Charge provider-reported usage even when the selected action is invalid.
        # A metering failure must not be silently treated as a free model call.
        try:
            self.usage_recorder(state, result.usage)
        except Exception as exc:
            if self.fallback_logger:
                self.fallback_logger(state, exc)
            return default, 'metering failure'
        if state.budget_exceeded():
            return default, 'budget exhausted'
        chosen = next((a for a in candidates if a.value == result.selected_action), None)
        if chosen is None:
            if self.fallback_logger:
                self.fallback_logger(state, ValueError('Model selected an ineligible action.'))
            return default, 'invalid-choice fallback'
        return chosen, 'model-selected from policy allowlist'

    def next_action(self, state: AgentState) -> PlanDecision:
        state.planning_mode = 'adaptive'
        # Reuse existing hard-limit policy; ignore its legacy sequence.
        legacy = super().next_action(state)
        if legacy.action == A.STOP:
            return legacy
        for i, action in enumerate(MANDATORY):
            if not observations(state, action):
                reasons = (
                    'Validate operational evidence before analysis.',
                    'Calculate plant KPIs using validated evidence.',
                    'Evaluate observed operational trends before diagnosis.',
                    'Evaluate source-grounded diagnostic rules before choosing contextual retrieval.',
                )
                return self._record_plan(state, action, reasons[i], MANDATORY[i+1:])

        diagnosis = observations(state, A.DIAGNOSE)[-1]
        # The reflector normally stops before this point; defend against resumed state too.
        if diagnosis.get('insufficient_evidence') is True or diagnosis.get('diagnosis_status') in {
            'blocked_by_source_grounded_guard', 'insufficient_evidence', 'unclassified_pattern'
        }:
            return PlanDecision(action=A.STOP, reason='Diagnostic evidence is insufficient; no fault is asserted.',
                                termination_reason=TerminationReason.INSUFFICIENT_EVIDENCE)

        if observations(state, A.GENERATE_REPORT):
            return self._record_plan(state, A.FINALIZE, 'Required evidence and the report are available.',
                                     termination_reason=TerminationReason.FINAL_ANSWER)

        # A normal directional trend does not prove plant health. Keep the knowledge
        # and historical checks when explicitly requested or when context is supplied.
        request = state.user_request.casefold()
        history_requested = any(word in request for word in ('history', 'historical', 'previous', 'prior', 'incident', 'recurr', 'histor', 'تاريخ', 'سابق', 'حوادث'))
        anomaly = observations(state, A.DETECT_ANOMALIES)[-1]
        normal = (diagnosis.get('diagnosis_status') == 'no_actionable_anomaly'
                  and anomaly.get('anomaly_detected') is False
                  and not (anomaly.get('early_warning') or {}).get('review_metrics')
                  and not state.diagnostic_context)
        required = (A.SEARCH_KNOWLEDGE,) if normal and not history_requested else CONTEXT
        pending = tuple(a for a in required if not observations(state, a))
        if pending:
            retry = next((a for a in pending if state.recovery_attempts.get(a.value, 0)), None)
            chosen, origin = (retry, 'bounded tool recovery') if retry else self._choose_context(state, pending)
            if origin == 'metering failure':
                return PlanDecision(action=A.STOP, reason='Model usage could not be recorded; execution stopped safely.',
                                    termination_reason=TerminationReason.NON_RECOVERABLE_ERROR)
            if state.budget_exceeded():
                return PlanDecision(action=A.STOP, reason='Model usage exhausted the configured budget.',
                                    termination_reason=TerminationReason.BUDGET_LIMIT_REACHED)
            reason = ('Retrieve contextual references for the observed diagnostic pattern.' if chosen == A.SEARCH_KNOWLEDGE
                      else 'Check plant-specific historical incidents for context; history cannot prove a current fault.')
            return self._record_plan(state, chosen, f'{reason} Selection: {origin}.',
                                     tuple(a for a in pending if a != chosen) + (A.GENERATE_REPORT, A.FINALIZE))

        searches = observations(state, A.SEARCH_KNOWLEDGE)
        if len(searches) == 1 and searches[0].get('match_count') == 0:
            # At most one expanded query. Reserve a tool call and turn for the report
            # and a turn below the existing planner's finalization hard limit.
            if state.turn_count + 2 < state.max_turns and state.tool_call_count + 2 < state.max_tool_calls:
                return self._record_plan(state, A.SEARCH_KNOWLEDGE,
                    'Replan: targeted retrieval returned zero matches. Broaden the query once; do not invent evidence.',
                    (A.GENERATE_REPORT, A.FINALIZE))

        note = 'No actionable trend was detected; historical retrieval was not required for this task. This is not proof of plant health.' if normal and not history_requested else 'Required contextual checks completed.'
        if searches and searches[-1].get('match_count') == 0:
            note += ' No matching contextual references were retrieved; report the evidence gap.'
        return self._record_plan(state, A.GENERATE_REPORT, note + ' Prepare a verification-oriented report.', (A.FINALIZE,))
