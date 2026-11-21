"""
Routing for the planner graph (Step A4): after each node, which node runs next.
Each function reads the state and returns a node name.
"""

from .nodes import (
    CALL_MODEL, CHECK_BUDGET, FINAL_TOOL, FINISH, NUDGE, RUN_TOOLS, VALIDATE_PLAN,
    final_calls, last_tool_calls,
)
from .state import PlannerState


def after_model(state: PlannerState) -> str:
    calls = last_tool_calls(state)
    if not calls:
        return NUDGE
    if any(call["name"] != FINAL_TOOL for call in calls):
        return RUN_TOOLS  # run tools first; a TripPlan in the same reply is validated after
    return VALIDATE_PLAN


def after_tools(state: PlannerState) -> str:
    return VALIDATE_PLAN if final_calls(state) else CALL_MODEL


def after_validate(state: PlannerState) -> str:
    return CHECK_BUDGET if state["plan"] is not None else CALL_MODEL


def after_budget(state: PlannerState) -> str:
    return FINISH if state["plan"] is not None else CALL_MODEL
