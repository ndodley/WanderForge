from decimal import Decimal

from django.db import transaction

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
        for i, act in enumerate(day_data.get("activities", []), start=1):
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

    trip.total_cost = total
    trip.save(update_fields=["total_cost"])
    return trip
