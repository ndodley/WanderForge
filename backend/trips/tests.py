"""Tests for the trips app:  python manage.py test trips"""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from guides.models import Guide

from .models import Activity, Day, Trip
from .sources import trip_sources


class TripSourcesTests(TestCase):
    """Step A8b: the trip page lists the owner's guides that the plan cites."""

    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", email="owner@test.dev", password="pass12345!")
        self.other = User.objects.create_user(username="other", email="other@test.dev", password="pass12345!")
        Guide.objects.create(owner=self.owner, title="Kyoto Wikivoyage", destination="Kyoto",
                             source_url="https://en.wikivoyage.org/wiki/Kyoto", license="CC BY-SA 4.0")
        Guide.objects.create(owner=self.other, title="Other Guide")
        self.trip = Trip.objects.create(owner=self.owner, title="Kyoto", destination="Kyoto", num_days=2,
                                        budget=400, is_public=True)
        day1 = Day.objects.create(trip=self.trip, day_number=1, notes="Bring a bike lock (Kyoto Wikivoyage, p. 11)")
        day2 = Day.objects.create(trip=self.trip, day_number=2)
        Activity.objects.create(day=day1, name="Bikes", description="Rent near the station (Kyoto Wikivoyage, p. 10).")
        Activity.objects.create(day=day2, name="Temple", description="Quiet in the morning (Kyoto Wikivoyage, p.10)")
        Activity.objects.create(day=day2, name="Dinner", description="Pontocho alley (about $40 for two)")
        Activity.objects.create(day=day2, name="Fake", description="Not my guide (Other Guide, p. 3)")

    def test_cited_guides_with_pages_link_and_license(self):
        self.assertEqual(trip_sources(self.trip), [{
            "title": "Kyoto Wikivoyage", "pages": [10, 11],
            "source_url": "https://en.wikivoyage.org/wiki/Kyoto", "license": "CC BY-SA 4.0",
        }])

    def test_no_citations_means_no_sources(self):
        trip = Trip.objects.create(owner=self.owner, title="Paris", destination="Paris", num_days=1, budget=100)
        Activity.objects.create(day=Day.objects.create(trip=trip, day_number=1), name="Louvre", description="Art")
        self.assertEqual(trip_sources(trip), [])

    def test_public_trip_shows_sources_to_other_users(self):
        client = APIClient()
        client.force_authenticate(self.other)
        sources = client.get(f"/api/trips/{self.trip.id}/").data["sources"]
        self.assertEqual([s["title"] for s in sources], ["Kyoto Wikivoyage"])
