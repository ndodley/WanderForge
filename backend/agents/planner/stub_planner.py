"""
Stub planner (Step 5): instant, free placeholder plan in the same shape as the AI plan.
Used with PLANNER_MODE=stub for offline work and tests.
"""

import time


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
