"""
Turns a trip request into a plan dict that trips.services.create_trip_from_plan() can save.

PLANNER_MODE in .env chooses how:
- "ai"   (default): an LLM writes the itinerary using structured output (Step A2).
- "stub": instant, free placeholder plan (Step 5), handy for offline testing.

Either way, the input (req) and the output (plan dict) have the same shape, so the
view, the database and the React pages do not change.
"""

import logging
import re
import time

from django.conf import settings
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from .llms import get_llm, model_name
from .prompts import SYSTEM_PROMPT, build_fix_prompt, build_user_prompt
from .schemas import TripPlan

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2  # first try + one self-correction

# Removes a leading "Day 1:", "Jan 5:" or "Day 2 - Jan 6:" from day titles; the UI shows those already.
_DAY_PREFIX = re.compile(r"^\s*((day\s*\d+|[A-Z][a-z]{2,8}\.?\s+\d{1,2})\s*[:\-–—]\s*)+", re.IGNORECASE)


class PlannerError(Exception):
    """The planner could not produce a usable plan. The message is safe to show users."""


def build_plan(req: dict, mode: str | None = None) -> dict:
    """Entry point used by the API view and the plan_trip command."""
    mode = mode or settings.PLANNER_MODE
    if mode == "stub":
        return build_stub_plan(req)
    return build_ai_plan(req)


# ---------------------------------------------------------------- AI planner (A2)

def build_ai_plan(req: dict) -> dict:
    provider = settings.PLANNER_PROVIDER
    num_days = req["num_days"]

    try:
        llm = get_llm(provider)
    except Exception as exc:  # missing key or model in .env
        logger.error("Planner LLM is not configured: %s", exc)
        raise PlannerError("The AI planner is not configured on the server.") from exc

    # include_raw=True returns {"raw": AIMessage, "parsed": TripPlan | None, "parsing_error": ...}
    planner = llm.with_structured_output(TripPlan, include_raw=True)
    messages = [SystemMessage(SYSTEM_PROMPT), HumanMessage(build_user_prompt(req))]

    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.perf_counter()
        try:
            result = planner.invoke(messages)
        except Exception as exc:  # timeout, rate limit, invalid key, provider outage...
            logger.exception("Planner LLM call failed (%s)", provider)
            raise PlannerError("The AI planner is unavailable right now. Please try again in a minute.") from exc

        _log_usage(provider, result.get("raw"), time.perf_counter() - start, attempt)
        plan: TripPlan | None = result.get("parsed")

        if plan is None:
            problem = f"the reply did not match the required format ({result.get('parsing_error')})"
        elif len(plan.days) != num_days:
            problem = f"it has {len(plan.days)} days instead of {num_days}"
        elif any(not day.activities for day in plan.days):
            problem = "a day has no activities"
        else:
            return _to_plan_dict(plan, req)

        logger.warning("Planner attempt %s rejected: %s", attempt, problem)
        # Show the model its previous answer and what was wrong, then ask again.
        if result.get("raw") is not None:
            messages.append(result["raw"] if isinstance(result["raw"], AIMessage) else AIMessage(str(result["raw"])))
        messages.append(HumanMessage(build_fix_prompt(problem, num_days)))

    raise PlannerError("The AI planner could not build a valid plan. Please try again.")


def _to_plan_dict(plan: TripPlan, req: dict) -> dict:
    """
    Convert the AI's TripPlan into the dict create_trip_from_plan() expects.

    Facts the user gave (destination, dates, travelers, budget, interests) come from
    the request, never from the AI. Text is trimmed to the database column sizes.
    """
    days = []
    for number, day in enumerate(plan.days, start=1):  # renumber 1..N, whatever the AI wrote
        days.append({
            "day_number": number,
            "title": (_DAY_PREFIX.sub("", day.title).strip() or day.title)[:200],
            "notes": day.notes,
            "activities": [
                {
                    "time_of_day": activity.time_of_day,
                    "name": activity.name[:200],
                    "description": activity.description,
                    "location": activity.location[:200],
                    "category": activity.category,
                    "estimated_cost": round(activity.estimated_cost, 2),
                }
                for activity in day.activities
            ],
        })

    return {
        "title": plan.title[:200],
        "destination": req["destination"],
        "start_date": req.get("start_date"),
        "travelers": req["travelers"],
        "budget": req["budget"],
        "interests": req.get("interests", ""),
        "summary": plan.summary,
        "days": days,
    }


def _log_usage(provider: str, raw, seconds: float, attempt: int) -> None:
    usage = getattr(raw, "usage_metadata", None) or {}
    logger.info(
        "Planner %s (%s) attempt %s: %s in + %s out tokens, %.1fs",
        provider, model_name(provider), attempt,
        usage.get("input_tokens", "?"), usage.get("output_tokens", "?"), seconds,
    )


# ---------------------------------------------------------------- stub planner (Step 5)

def build_stub_plan(req: dict) -> dict:
    """Instant placeholder plan in the same shape as the AI plan. Costs nothing."""
    time.sleep(1)  # lets the frontend show its loading spinner

    destination = req["destination"]
    days = []
    for n in range(1, req["num_days"] + 1):
        days.append({
            "day_number": n,
            "title": f"Exploring {destination}, day {n}",
            "activities": [
                {"time_of_day": "morning", "name": f"Walking tour of {destination}",
                 "category": "sightseeing", "estimated_cost": 0,
                 "description": "Placeholder from the stub planner."},
                {"time_of_day": "afternoon", "name": "Top-rated local museum",
                 "category": "culture", "estimated_cost": 20,
                 "description": "Placeholder from the stub planner."},
                {"time_of_day": "evening", "name": "Dinner at a local favorite",
                 "category": "food", "estimated_cost": 40,
                 "description": "Placeholder from the stub planner."},
            ],
        })

    return {
        "title": f"{req['num_days']} days in {destination}",
        "destination": destination,
        "start_date": req.get("start_date"),
        "travelers": req["travelers"],
        "budget": req["budget"],
        "interests": req.get("interests", ""),
        "summary": f"(Stub plan) A {req['num_days']}-day trip to {destination}.",
        "days": days,
    }
