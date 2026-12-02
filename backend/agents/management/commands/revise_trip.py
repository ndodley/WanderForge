"""
python manage.py revise_trip 12 "Make day 2 cheaper"

Follow-up edit from the terminal (Step A6): the agent changes only the days it needs to,
prints what changed (before -> after), then saves it. Add --dry-run to only preview.
Test models: --provider gemini (main model), --no-fallback (no backups).
"""

import time

from django.core.management.base import BaseCommand, CommandError

from agents.planner import PlannerError, revise_plan
from agents.planner.logging_utils import short_args
from trips.models import Trip
from trips.services import apply_revision, trip_to_dict


class Command(BaseCommand):
    help = "Change part of a saved trip with the AI, e.g. \"Make day 2 cheaper\""

    def add_arguments(self, parser):
        parser.add_argument("trip_id", type=int)
        parser.add_argument("instruction")
        parser.add_argument("--dry-run", action="store_true", help="show the change but don't save it")
        parser.add_argument("--provider", choices=["openai", "gemini"], default=None, help="override PLANNER_PROVIDER")
        parser.add_argument("--no-fallback", action="store_true", help="ignore PLANNER_FALLBACKS (main model only)")

    def handle(self, *args, **opts):
        trip = Trip.objects.prefetch_related("days__activities").filter(pk=opts["trip_id"]).first()
        if not trip:
            raise CommandError(f"No trip with id {opts['trip_id']}")
        before = trip_to_dict(trip)
        req = {**before, "instruction": opts["instruction"], "user_id": trip.owner_id}  # the owner's guides (A8)

        start = time.perf_counter()
        try:
            revision = revise_plan(req, provider=opts["provider"], fallbacks=[] if opts["no_fallback"] else None)
        except PlannerError as exc:
            raise CommandError(str(exc)) from exc
        seconds = time.perf_counter() - start

        for call in revision.get("tool_calls", []):
            self.stdout.write(self.style.WARNING(f"tool: {call['tool']}({short_args(call['args'], limit=100)})"))
            result = call["result"]
            if isinstance(result, dict) and ("message" in result or "error" in result):
                self.stdout.write(f"      {result.get('message') or result.get('error')}")

        self.stdout.write(self.style.MIGRATE_HEADING(f"\n{trip.title} (trip #{trip.id})"))
        self.stdout.write(f"Request: \"{opts['instruction']}\"")
        self.stdout.write(self.style.SUCCESS(f"Change: {revision['change_summary']}"))
        old_days = {d["day_number"]: d for d in before["current_days"]}
        for day in revision["days"]:
            old = old_days[day["day_number"]]
            old_cost = sum(a["estimated_cost"] for a in old["activities"])
            new_cost = sum(a["estimated_cost"] for a in day["activities"])
            self.stdout.write(self.style.MIGRATE_LABEL(
                f"\nDay {day['day_number']}: {old['title']}  ->  {day['title']}   (${old_cost:,.0f} -> ${new_cost:,.0f})"))
            for a in day["activities"]:
                price = "Free" if a["estimated_cost"] == 0 else f"${a['estimated_cost']:,.0f}"
                self.stdout.write(f"  {a['time_of_day']:<9} {a['name']} [{a['category']}] {price}")
        unchanged = [n for n in old_days if n not in revision["changed_days"]]
        self.stdout.write(f"\nUnchanged days: {', '.join(map(str, unchanged)) or 'none'}")
        self.stdout.write(f"Models: {' -> '.join(revision.get('models', []))} · {seconds:.1f} s")

        if opts["dry_run"]:
            self.stdout.write(self.style.WARNING("Dry run: nothing saved."))
            return
        old_total = trip.total_cost
        apply_revision(trip, revision)
        self.stdout.write(self.style.SUCCESS(
            f"Saved. Trip total ${old_total:,.0f} -> ${trip.total_cost:,.0f} of ${trip.budget:,.0f} budget"))
