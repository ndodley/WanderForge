"""
Turns a validated TripPlan into the dict that trips.services.create_trip_from_plan() saves.
"""

import re

from .schemas import DayPlan, TripPlan

# Removes a leading "Day 1:", "Jan 5:" or "Day 2 - Jan 6:" from day titles; the UI shows those already.
_DAY_PREFIX = re.compile(r"^\s*((day\s*\d+|[A-Z][a-z]{2,8}\.?\s+\d{1,2})\s*[:\-–—]\s*)+", re.IGNORECASE)


def trip_facts(req: dict) -> dict:
    """The facts the user gave. Every plan (AI or stub) copies these from the request, never from the AI."""
    return {
        "destination": req["destination"],
        "start_date": req.get("start_date"),
        "travelers": req["travelers"],
        "budget": req["budget"],
        "interests": req.get("interests", ""),
    }


def to_day_dict(day: DayPlan, number: int) -> dict:
    """One AI day as the dict the trips app saves: clean title, text trimmed to the column sizes."""
    return {
        "day_number": number,
        "title": (_DAY_PREFIX.sub("", day.title).strip() or day.title)[:200],
        "notes": day.notes,
        "weather": day.weather[:120],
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
    }


def to_plan_dict(plan: TripPlan, req: dict, tool_log: list[dict]) -> dict:
    """
    Convert the AI's TripPlan into the dict create_trip_from_plan() expects.

    Facts the user gave (destination, dates, travelers, budget, interests) come from
    the request, never from the AI. Text is trimmed to the database column sizes.
    """
    # renumber 1..N, whatever the AI wrote
    days = [to_day_dict(day, number) for number, day in enumerate(plan.days, start=1)]

    return {
        "title": plan.title[:200],
        **trip_facts(req),
        "summary": plan.summary,
        "days": days,
        "tool_calls": tool_log,  # not saved; shown by plan_trip and in logs
    }
