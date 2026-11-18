"""
Test the agent tools on their own, without the AI (free).

    python manage.py try_tools weather "Paris, France" --start 2027-02-02 --days 2
    python manage.py try_tools budget 40 90 230 --budget 2000
"""

import datetime as dt
import json

from django.core.management.base import BaseCommand, CommandError

from agents.integrations import fetch_weather
from agents.tools import compute_budget


class Command(BaseCommand):
    help = "Run an agent tool directly (weather or budget) and print its result"

    def add_arguments(self, parser):
        sub = parser.add_subparsers(dest="tool", required=True)

        weather = sub.add_parser("weather", help="weather for a city and dates")
        weather.add_argument("city")
        weather.add_argument("--start", default=(dt.date.today() + dt.timedelta(days=3)).isoformat(), help="YYYY-MM-DD")
        weather.add_argument("--days", type=int, default=3)

        budget = sub.add_parser("budget", help="add up costs and compare with a budget")
        budget.add_argument("costs", nargs="+", type=float)
        budget.add_argument("--budget", type=float, required=True)

    def handle(self, *args, **opts):
        if opts["tool"] == "weather":
            result = fetch_weather(opts["city"], opts["start"], opts["days"])
        elif opts["tool"] == "budget":
            result = compute_budget(opts["costs"], opts["budget"])
        else:
            raise CommandError("Unknown tool")
        self.stdout.write(json.dumps(result, indent=2, ensure_ascii=False))
