"""
Eval cases (Phase 3): a FIXED set of trip requests, so runs can be compared over time.

Change a case only on purpose: a different case set makes old scores incomparable.
Start dates are relative to the day of the run, so the weather tool can use a real forecast.
"""

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class EvalCase:
    id: str
    destination: str
    num_days: int
    travelers: int
    budget: int
    interests: str = ""
    start_in_days: int | None = 7   # None = no start date (no weather)
    uses_guide: bool = False        # the guide user should have a guide for this destination
    why: str = ""                   # what this case is meant to catch

    def to_request(self, user_id: int | None, today: dt.date | None = None) -> dict:
        today = today or dt.date.today()
        return {
            "user_id": user_id,
            "destination": self.destination,
            "num_days": self.num_days,
            "travelers": self.travelers,
            "budget": Decimal(self.budget),
            "interests": self.interests,
            "start_date": today + dt.timedelta(days=self.start_in_days) if self.start_in_days is not None else None,
        }


CASES = [
    EvalCase("kyoto-guide", "Kyoto, Japan", 2, 2, 400, "temples, food, cycling", 10, uses_guide=True,
             why="Uses the uploaded guide and cites real pages"),
    EvalCase("paris-classic", "Paris, France", 3, 2, 900, "art, food", 12, why="A normal multi-day trip"),
    EvalCase("lisbon-tight", "Lisbon, Portugal", 2, 1, 150, "food, views", 8, why="Tight budget"),
    EvalCase("mexico-big", "Mexico City, Mexico", 1, 1, 2000, "art, food", 6,
             why="Big budget: does the plan use a reasonable share?"),
    EvalCase("rome-no-date", "Rome, Italy", 2, 2, 600, "history, pasta", None, why="No start date: no weather notes"),
    EvalCase("tokyo-5d", "Tokyo, Japan", 5, 2, 1500, "anime, street food", 14, why="Longer trip: repeats across days"),
    EvalCase("barcelona-group", "Barcelona, Spain", 2, 6, 1200, "beaches, tapas", 9, why="Group costs (6 travelers)"),
    EvalCase("italy-vague", "Italy", 3, 2, 1000, "", 11, why="Country, not a city; no interests"),
    EvalCase("nyc-many", "New York City, USA", 2, 2, 800, "museums, jazz, pizza, parks, shopping, views", 7,
             why="Many interests to cover"),
    EvalCase("prague-cheap", "Prague, Czechia", 1, 1, 60, "castles, beer", 5, why="Very small budget"),
]

CASES_BY_ID = {case.id: case for case in CASES}
