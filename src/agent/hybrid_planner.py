from collections.abc import Callable
from typing import Any

from src.agent.planner import AgentAction, PlanDecision, Planner
from src.agent.state import AgentState, TerminationReason


UsageRecorder = Callable[[AgentState, dict[str, Any]], None]
BudgetGuard = Callable[[AgentState, str, int, int], bool]
FallbackLogger = Callable[[AgentState, Exception], None]


class HybridPlanner(Planner):
    """
    Bounded agentic planner with deterministic safety fallback.

    - In review mode (default for backwards compatibility), the deterministic
      policy picks the action and Gemini provides the audit-safe rationale.
    - In agentic mode (agentic_mode=True), Gemini dynamically selects the next
      approved action from the computed allowlist of remaining safe tools.
      Any invalid/disallowed choice or API error falls back safely to policy.
    """

    def __init__(
        self,
        *,
        reasoner: Any,
        usage_recorder: UsageRecorder,
        budget_guard: BudgetGuard | None = None,
        fallback_logger: FallbackLogger | None = None,
        model: str = "gemini-3.5-flash-lite",
        preflight_input_tokens: int = 6000,
        max_output_tokens: int = 160,
        agentic_mode: bool = False,
    ) -> None:
        self.reasoner = reasoner
        self.usage_recorder = usage_recorder
        self.budget_guard = budget_guard
        self.fallback_logger = fallback_logger
        self.model = model
        self.preflight_input_tokens = preflight_input_tokens
        self.max_output_tokens = max_output_tokens
        self.agentic_mode = agentic_mode

    def _allowed_next_actions(self, state: AgentState) -> list[str]:
        """Compute the strictly bounded set of valid next actions."""
        if not self._has_observation(state, AgentAction.VALIDATE_DATA.value):
            return [AgentAction.VALIDATE_DATA.value]

        ordered = (
            AgentAction.CALCULATE_KPIS,
            AgentAction.DETECT_ANOMALIES,
            AgentAction.SEARCH_KNOWLEDGE,
            AgentAction.SEARCH_MEMORY,
            AgentAction.DIAGNOSE,
            AgentAction.GENERATE_REPORT,
        )
        remaining = [
            action.value
            for action in ordered
            if not self._has_observation(state, action.value)
        ]

        if self._has_observation(state, AgentAction.DIAGNOSE.value):
            if AgentAction.GENERATE_REPORT.value not in remaining:
                remaining.append(AgentAction.FINALIZE.value)

        return remaining or [AgentAction.FINALIZE.value]

    def next_action(self, state: AgentState) -> PlanDecision:
        deterministic = super().next_action(state)

        if deterministic.action in {
            AgentAction.STOP,
            AgentAction.FINALIZE,
        }:
            return deterministic

        if self.budget_guard is not None and not self.budget_guard(
            state,
            self.model,
            self.preflight_input_tokens,
            self.max_output_tokens,
        ):
            return PlanDecision(
                action=AgentAction.STOP,
                reason=(
                    "The remaining task budget is below the conservative "
                    "preflight allowance required for the next LLM "
                    "reasoning call."
                ),
                termination_reason=TerminationReason.BUDGET_LIMIT_REACHED,
            )

        try:
            if self.agentic_mode and hasattr(self.reasoner, "choose_next_action"):
                allowed = self._allowed_next_actions(state)
                result = self.reasoner.choose_next_action(
                    state=state,
                    allowed_actions=allowed,
                    fallback_action=deterministic.action.value,
                    fallback_reason=deterministic.reason,
                )
                chosen_value = result.selected_action
                if chosen_value not in allowed:
                    raise RuntimeError(
                        f"Disallowed agentic action: {chosen_value!r}"
                    )
                chosen_action = AgentAction(chosen_value)
                termination = (
                    TerminationReason.FINAL_ANSWER
                    if chosen_action == AgentAction.FINALIZE
                    else None
                )
                self.usage_recorder(state, result.usage)
                return PlanDecision(
                    action=chosen_action,
                    reason=result.decision_summary,
                    termination_reason=termination,
                )

            result = self.reasoner.review_candidate(
                state=state,
                candidate_action=deterministic.action.value,
                fallback_reason=deterministic.reason,
            )
        except Exception as exc:
            if self.fallback_logger is not None:
                self.fallback_logger(state, exc)

            return deterministic

        self.usage_recorder(state, result.usage)

        return PlanDecision(
            action=deterministic.action,
            reason=result.decision_summary,
            termination_reason=deterministic.termination_reason,
        )
