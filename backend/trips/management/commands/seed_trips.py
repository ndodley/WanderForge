from django.core.management.base import BaseCommand

from accounts.models import User
from trips.sample_plans import SAMPLE_PLANS
from trips.services import create_trip_from_plan


class Command(BaseCommand):
    help = "Create a demo user with sample public trips"

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            email="demo@wanderforge.dev", defaults={"username": "demo"}
        )
        if created:
            user.set_password("Demo#2026")
            user.save()

        if user.trips.exists():
            self.stdout.write("Demo trips already exist. Skipping.")
            return

        for plan in SAMPLE_PLANS:
            trip = create_trip_from_plan(user, plan)
            trip.is_public = True
            trip.save(update_fields=["is_public"])
            self.stdout.write(f"Created: {trip.title} (total ${trip.total_cost})")

        self.stdout.write(self.style.SUCCESS("Done. Log in as demo@wanderforge.dev / Demo#2026"))
