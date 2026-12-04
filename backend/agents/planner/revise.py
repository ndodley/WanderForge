"""
Follow-up edits (Step A6): change part of a saved trip, e.g. "Make day 2 cheaper".

The model returns only the days it changed (TripRevision). Our code merges them into the
saved trip, so days the traveler didn't ask about cannot change. The shared graph still
checks the budget of the WHOLE trip after the change (merged_costs).

req = trips.services.trip_to_dict(trip) + {"instruction": "..."}
"""

from pydantic import ValidationError

from agents.guardrails import find_output_problems, plan_texts

from .converters import to_day_dict
from .schemas import TripRevision


def check_revision(args: dict, req: dict) -> tuple[TripRevision | None, str]:
    """Validate the model's revision. Returns (revision, "") or (None, problem)."""
    try:
        revision = TripRevision.model_validate(args)
    except ValidationError as exc:
        return None, f"it does not match the TripRevision format ({exc.error_count()} errors: {str(exc)[:300]})"
    numbers = [day.day_number for day in revision.changed_days]
    if not numbers:
        return None, "it changes no days; include at least one changed day"
    if len(set(numbers)) != len(numbers):
        return None, f"a day appears more than once ({numbers})"
    missing = [n for n in numbers if not 1 <= n <= req["num_days"]]
    if missing:
        return None, f"day {missing[0]} does not exist (the trip has days 1 to {req['num_days']})"
    if any(not day.activities for day in revision.changed_days):
        return None, "a changed day has no activities"
    problem = find_output_problems(  # Phase 3 guardrail
        [revision.change_summary, revision.trip_summary, *plan_texts(revision.changed_days)])
    if problem:
        return None, problem
    return revision, ""


def merged_costs(revision: TripRevision, req: dict) -> list[float]:
    """Every activity cost in the trip AFTER the change: new days replace old ones, the rest stay."""
    changed = {day.day_number: day for day in revision.changed_days}
    costs = []
    for day in req["current_days"]:
        if day["day_number"] in changed:
            costs += [activity.estimated_cost for activity in changed[day["day_number"]].activities]
        else:
            costs += [float(activity["estimated_cost"]) for activity in day["activities"]]
    return costs


def to_revision_dict(revision: TripRevision, req: dict, tool_log: list[dict]) -> dict:
    """The changed days as the dicts trips.services.apply_revision() saves."""
    current = {day["day_number"]: day for day in req["current_days"]}
    days = []
    for day in sorted(revision.changed_days, key=lambda d: d.day_number):
        data = to_day_dict(day, day.day_number)
        if not data["weather"]:  # keep the saved weather note if the model left it empty
            data["weather"] = current[day.day_number].get("weather", "")
        days.append(data)
    return {
        "changed_days": [day["day_number"] for day in days],
        "change_summary": revision.change_summary.strip(),
        "summary": revision.trip_summary.strip(),
        "days": days,
        "tool_calls": tool_log,  # not saved; shown by revise_trip and in logs
    }
