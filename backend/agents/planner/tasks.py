"""
Agent tasks for the planner (see graph/task.py).

CREATE_TRIP: plan a new trip. Same behavior as Steps A2-A5: the model finishes with TripPlan,
check_plan validates it, check_budget adds up every activity, to_plan_dict builds the saved dict.
"""

from agents.graph.task import AgentTask

from .converters import to_plan_dict
from .prompts import SYSTEM_PROMPT, build_fix_prompt, build_user_prompt
from .schemas import TripPlan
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
)
