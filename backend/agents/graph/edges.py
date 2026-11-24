"""
Routing for the planner graph (Step A4): after each node, which node runs next.
Each function reads the state and returns a node name. Routes that need the task's
final tool name are built by make_*(task).
"""

from .nodes import (
    CALL_MODEL, CHECK_BUDGET, FINISH, NUDGE, RUN_TOOLS, VALIDATE_PLAN,
    final_calls, last_tool_calls,
)
from .state import PlannerState
from .task import AgentTask


def make_after_model(task: AgentTask):
    def after_model(state: PlannerState) -> str:
        calls = last_tool_calls(state)
        if not calls:
            return NUDGE
        if any(call["name"] != task.final_tool_name for call in calls):
            return RUN_TOOLS  # run tools first; a final answer in the same reply is validated after
        return VALIDATE_PLAN

    return after_model


def make_after_tools(task: AgentTask):
    def after_tools(state: PlannerState) -> str:
        return VALIDATE_PLAN if final_calls(state, task) else CALL_MODEL

    return after_tools


def after_validate(state: PlannerState) -> str:
    return CHECK_BUDGET if state["answer"] is not None else CALL_MODEL


def after_budget(state: PlannerState) -> str:
    return FINISH if state["answer"] is not None else CALL_MODEL
