"""
Tests for the Open-Meteo weather client with a fake HTTP server (no network):  python manage.py test agents
"""

import datetime as dt
from unittest import mock

import httpx
from django.test import SimpleTestCase

from . import open_meteo

TODAY = dt.date(2026, 12, 6)
LISBON = {"results": [{"name": "Lisbon", "country": "Portugal", "latitude": 38.7, "longitude": -9.1}]}


def fake_server(handler):
    """Makes open_meteo use an httpx client whose requests go to `handler` instead of the internet."""
    return mock.patch.object(open_meteo, "make_client",
                             return_value=httpx.Client(transport=httpx.MockTransport(handler)))


def answers(requests):
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if "geocoding" in request.url.host:
            return httpx.Response(200, json=LISBON)
        if "archive" in request.url.host:
            return httpx.Response(200, json={"daily": {
                "time": ["2025-06-01"], "temperature_2m_max": [26.4], "temperature_2m_min": [17.0],
                "precipitation_sum": [0.0], "weather_code": [0]}})
        return httpx.Response(200, json={"daily": {
            "time": ["2026-12-08", "2026-12-09"], "temperature_2m_max": [15.2, None],
            "temperature_2m_min": [9.6, 8.0], "precipitation_probability_max": [80, None], "weather_code": [61, 999]}})
    return handler


class WeatherTests(SimpleTestCase):
    def test_forecast_for_the_next_days(self):
        requests = []
        with fake_server(answers(requests)):
            weather = open_meteo.fetch_weather("Lisbon, Portugal", "2026-12-08", 2, today=TODAY)
        self.assertEqual(weather["place"], "Lisbon, Portugal")
        self.assertEqual(weather["source"], "forecast")
        self.assertEqual(weather["days"][0], {"date": "2026-12-08", "conditions": "light rain",
                                              "high": "15°C / 59°F", "low": "10°C / 49°F", "rain_chance": "80%"})
        self.assertEqual(weather["days"][1]["conditions"], "mixed")  # unknown weather code
        self.assertEqual(weather["days"][1]["high"], "?")            # missing value
        self.assertEqual(requests[0].url.params["name"], "Lisbon")    # "Lisbon, Portugal" -> "Lisbon"

    def test_far_future_uses_last_years_weather(self):
        requests = []
        with fake_server(answers(requests)):
            weather = open_meteo.fetch_weather("Lisbon", "2027-06-01", 1, today=TODAY)
        self.assertEqual(weather["source"], "typical weather (same dates last year)")
        self.assertEqual(requests[1].url.params["start_date"], "2026-06-01")
        self.assertEqual(weather["days"][0]["rain_mm"], 0.0)

    def test_unknown_place_bad_date_and_outage_are_errors_not_crashes(self):
        with fake_server(lambda request: httpx.Response(200, json={})):
            self.assertIn("Could not find", open_meteo.fetch_weather("Atlantis", "2026-12-08", 1, today=TODAY)["error"])
        self.assertIn("YYYY-MM-DD", open_meteo.fetch_weather("Lisbon", "next Friday", 1)["error"])
        with fake_server(lambda request: httpx.Response(503)):
            self.assertIn("Weather service unavailable",
                          open_meteo.fetch_weather("Lisbon", "2026-12-08", 1, today=TODAY)["error"])
