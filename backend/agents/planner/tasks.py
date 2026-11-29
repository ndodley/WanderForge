"""
Agent tasks for the planner (see graph/task.py).

CREATE_TRIP: plan a new trip. Same behavior as Steps A2-A5: the model finishes with TripPlan,
check_plan validates it, check_budget adds up every activity, to_plan_dict builds the saved dict.

REVISE_TRIP (Step A6): change part of a saved trip. The model finishes with TripRevision (only the
changed days); check_budget adds up the whole trip after the change; unchanged days stay as saved.
"""

from agents.graph.task import AgentTask

from .converters import to_plan_dict
from .prompts import (
    REVISE_SYSTEM_PROMPT, SYSTEM_PROMPT, build_fix_prompt, build_revise_budget_fix_prompt, build_revise_fix_prompt,
    build_revise_prompt,
    build_user_prompt,
)
from .revise import check_revision, merged_costs, to_revision_dict
from .schemas import TripPlan, TripRevision
from .validation import check_plan


def plan_costs(plan: TripPlan, req: dict) -> list[float]:
    """Every activity cost in the plan, for the guaranteed budget check."""
    return [activity.estimated_cost for day in plan.days for activity in day.activities]


CREATE_TRIP = AgentTask(
    name="create_trip",
    final_tool=TripPlan,
    system_prompt=SYSTEM_PROMPT,
    build_user_prompt=build_user_prompt,
    validate=lambda args, req: check_plan(args, req["num_days"]),
    fix_prompt=lambda problem, req: build_fix_prompt(problem, req["num_days"]),
    budget_costs=plan_costs,
    to_result=to_plan_dict,
    describe_answer=lambda plan: f"Plan ready: {len(plan.days)} days, "
                                 f"{sum(len(day.activities) for day in plan.days)} activities",
)


REVISE_TRIP = AgentTask(
    name="revise_trip",
    final_tool=TripRevision,
    system_prompt=REVISE_SYSTEM_PROMPT,
    build_user_prompt=build_revise_prompt,
    validate=check_revision,
    fix_prompt=lambda problem, req: build_revise_fix_prompt(problem, req["num_days"]),
    budget_costs=merged_costs,
    to_result=to_revision_dict,
    budget_fix_prompt=build_revise_budget_fix_prompt,
    describe_answer=lambda revision: "Changed day " + ", ".join(
        str(day.day_number) for day in sorted(revision.changed_days, key=lambda d: d.day_number)),
)
