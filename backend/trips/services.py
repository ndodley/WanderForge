from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from .models import Activity, Day, Trip


@transaction.atomic  # all-or-nothing: if one activity fails, nothing is saved
def create_trip_from_plan(owner, plan: dict) -> Trip:
    trip = Trip.objects.create(
        owner=owner,
        title=plan["title"],
        destination=plan["destination"],
        start_date=plan.get("start_date"),
        num_days=len(plan["days"]),
        travelers=plan.get("travelers", 1),
        budget=Decimal(str(plan["budget"])),
        interests=plan.get("interests", ""),
        summary=plan.get("summary", ""),
        # "openai · gpt-6-luna" -> "gpt-6-luna"; two models if a backup finished the plan
        planned_with=" → ".join(label.split(" · ")[-1] for label in plan.get("models", []))[:200],
    )

    total = Decimal("0")
    for day_data in plan["days"]:
        day = Day.objects.create(
            trip=trip,
            day_number=day_data["day_number"],
            title=day_data.get("title", ""),
            notes=day_data.get("notes", ""),
            weather=day_data.get("weather", ""),
        )
        total += _create_activities(day, day_data.get("activities", []))

    trip.total_cost = total
    trip.save(update_fields=["total_cost"])
    return trip


def trip_to_dict(trip: Trip) -> dict:
    """A saved trip as plain data for the AI (Step A6 follow-up edits)."""
    return {
        "trip_id": trip.id,
        "destination": trip.destination,
        "start_date": trip.start_date,
        "num_days": trip.num_days,
        "travelers": trip.travelers,
        "budget": trip.budget,
        "interests": trip.interests,
        "summary": trip.summary,
        "current_days": [
            {
                "day_number": day.day_number,
                "title": day.title,
                "notes": day.notes,
                "weather": day.weather,
                "activities": [
                    {
                        "time_of_day": a.time_of_day,
                        "name": a.name,
                        "location": a.location,
                        "category": a.category,
                        "estimated_cost": float(a.estimated_cost),
                    }
                    for a in day.activities.all()
                ],
            }
            for day in trip.days.all()
        ],
    }


@transaction.atomic  # all-or-nothing: the trip is never left half-edited
def apply_revision(trip: Trip, revision: dict) -> Trip:
    """
    Replace only the days in revision["days"] (Step A6). Other days are not touched.
    Recalculates the trip's total cost and updates its summary.
    """
    for day_data in revision["days"]:
        day = trip.days.get(day_number=day_data["day_number"])
        day.title = day_data.get("title", day.title)
        day.notes = day_data.get("notes", day.notes)
        day.weather = day_data.get("weather", day.weather)
        day.save(update_fields=["title", "notes", "weather"])
        day.activities.all().delete()
        _create_activities(day, day_data.get("activities", []))

    if revision.get("summary"):
        trip.summary = revision["summary"]
    trip.total_cost = Activity.objects.filter(day__trip=trip).aggregate(total=Sum("estimated_cost"))["total"] or 0
    trip.save(update_fields=["summary", "total_cost", "updated_at"])
    return trip


def _create_activities(day: Day, activities: list[dict]) -> Decimal:
    """Create a day's activities in order. Returns their total cost."""
    total = Decimal("0")
    for i, act in enumerate(activities, start=1):
        cost = Decimal(str(act.get("estimated_cost", 0)))
        Activity.objects.create(
            day=day,
            order=act.get("order", i),
            time_of_day=act.get("time_of_day", "morning"),
            name=act["name"],
            description=act.get("description", ""),
            location=act.get("location", ""),
            category=act.get("category", "other"),
            estimated_cost=cost,
        )
        total += cost
    return total
