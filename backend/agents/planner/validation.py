"""
Checks the AI's final answer (the TripPlan tool call) before it is saved.

If a check fails, the problem text goes back to the model so it can fix the plan.
"""

from pydantic import ValidationError

from .schemas import TripPlan


def check_plan(args: dict, num_days: int) -> tuple[TripPlan | None, str]:
    """Validate the final plan. Returns (plan, "") or (None, problem)."""
    try:
        plan = TripPlan.model_validate(args)
    except ValidationError as exc:
        return None, f"it does not match the TripPlan format ({exc.error_count()} errors: {str(exc)[:300]})"
    if len(plan.days) != num_days:
        return None, f"it has {len(plan.days)} days instead of {num_days}"
    if any(not day.activities for day in plan.days):
        return None, "a day has no activities"
    return plan, ""
