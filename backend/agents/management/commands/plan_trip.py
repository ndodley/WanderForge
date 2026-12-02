"""
python manage.py plan_trip "Rome, Italy" --days 2 --travelers 2 --budget 800 --interests "history, pasta"

Runs the trip planner from the terminal (no browser) and prints the itinerary.
Add --save to store it as a trip for a user, e.g. --save demo@wanderforge.dev
Add --user EMAIL to let the agent search that user's travel guides (Step A8); --save implies it.
Test models: --provider gemini (main model), --no-fallback (no backups).
"""

import datetime
import time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from agents.planner import PlannerError, build_plan
from agents.planner.logging_utils import short_args
from trips.services import create_trip_from_plan


class Command(BaseCommand):
    help = "Plan a trip with the AI (or stub) planner and print the itinerary"

    def add_arguments(self, parser):
        parser.add_argument("destination")
        parser.add_argument("--days", type=int, default=2)
        parser.add_argument("--travelers", type=int, default=1)
        parser.add_argument("--budget", type=Decimal, default=Decimal("500"))
        parser.add_argument("--interests", default="")
        parser.add_argument("--start-date", type=datetime.date.fromisoformat, default=None, help="YYYY-MM-DD")
        parser.add_argument("--mode", choices=["ai", "stub"], default=None, help="override PLANNER_MODE")
        parser.add_argument("--save", metavar="EMAIL", help="save the plan as a trip owned by this user")
        parser.add_argument("--user", metavar="EMAIL", help="search this user's travel guides (default: the --save user)")
        parser.add_argument("--provider", choices=["openai", "gemini"], default=None, help="override PLANNER_PROVIDER")
        parser.add_argument("--no-fallback", action="store_true", help="ignore PLANNER_FALLBACKS (main model only)")

    def handle(self, *args, **opts):
        if not 1 <= opts["days"] <= 14:
            raise CommandError("--days must be between 1 and 14")

        user = None
        email = opts["user"] or opts["save"]
        if email:
            user = get_user_model().objects.filter(email=email.lower()).first()
            if not user:
                raise CommandError(f"No user with email {email}")

        req = {
            "user_id": user.id if user else None,
            "destination": opts["destination"],
            "num_days": opts["days"],
            "travelers": opts["travelers"],
            "budget": opts["budget"],
            "interests": opts["interests"],
            "start_date": opts["start_date"],
        }

        start = time.perf_counter()
        try:
            plan = build_plan(req, mode=opts["mode"], provider=opts["provider"],
                              fallbacks=[] if opts["no_fallback"] else None)
        except PlannerError as exc:
            raise CommandError(str(exc)) from exc
        seconds = time.perf_counter() - start

        self.print_plan(plan, seconds)

        if opts["save"]:
            user = get_user_model().objects.filter(email=opts["save"].lower()).first()
            if not user:
                raise CommandError(f"No user with email {opts['save']}")
            trip = create_trip_from_plan(user, plan)
            self.stdout.write(self.style.SUCCESS(f"Saved as trip #{trip.id} for {user.email}"))

    def print_plan(self, plan: dict, seconds: float):
        for call in plan.get("tool_calls", []):
            self.stdout.write(self.style.WARNING(f"tool: {call['tool']}({short_args(call['args'], limit=100)})"))
            result = call["result"]
            if call["tool"] == "search_my_guides" and result.get("results"):
                for hit in result["results"]:
                    self.stdout.write(f"      {hit['guide']} p. {hit['page']} (relevance {hit['relevance']}): "
                                      f"{hit['text'][:90]}...")
            elif call["tool"] == "get_weather" and "days" in result:
                for day in result["days"]:
                    self.stdout.write(f"      {day['date']}: {day['conditions']}, {day['low']} to {day['high']}")
            elif "message" in result or "error" in result:
                self.stdout.write(f"      {result.get('message') or result.get('error')}")

        total = 0.0
        self.stdout.write(self.style.MIGRATE_HEADING(f"\n{plan['title']}"))
        self.stdout.write(plan["summary"])
        for day in plan["days"]:
            self.stdout.write(self.style.MIGRATE_LABEL(f"\nDay {day['day_number']}: {day['title']}"))
            if day.get("weather"):
                self.stdout.write(f"  Weather: {day['weather']}")
            for act in day["activities"]:
                cost = float(act["estimated_cost"])
                total += cost
                price = "Free" if cost == 0 else f"${cost:,.0f}"
                where = f" ({act['location']})" if act.get("location") else ""
                self.stdout.write(f"  {act['time_of_day']:<9} {act['name']}{where} [{act['category']}] {price}")
            if day.get("notes"):
                self.stdout.write(f"  Tip: {day['notes']}")

        budget = float(plan["budget"])
        style = self.style.SUCCESS if total <= budget else self.style.ERROR
        self.stdout.write(style(f"\nTotal ${total:,.0f} of ${budget:,.0f} budget · {seconds:.1f} s"))
        if plan.get("models"):
            note = "  (fallback used)" if len(plan["models"]) > 1 else ""
            self.stdout.write(f"Models: {' -> '.join(plan['models'])}{note}")
