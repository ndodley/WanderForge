"""
Rate limits and the daily AI allowance (Phase 3). Checked BEFORE the AI runs, so a blocked request costs nothing.

.env (0 = no limit):
    AI_PLANS_PER_HOUR=10       plans per user in any 60 minutes
    AI_EDITS_PER_HOUR=30       edits per user in any 60 minutes
    AI_DAILY_BUDGET_USD=1.00   estimated AI cost per user per day (resets at midnight)

Staff users have no limits. Nothing is limited in stub mode (no AI, no cost).

Example: the 11th plan within an hour ->
    429 {"detail": "You've planned 10 trips in the last hour. Try again in 12 minutes.", "retry_after": 712}
"""

import datetime as dt
import math
from dataclasses import dataclass

from django.conf import settings
from django.utils import timezone

from agents.models import AIUsage

from .tracking import spent_today, start_of_today

HOUR = dt.timedelta(hours=1)
WORDS = {"plan": ("planned", "trip", "trips"), "edit": ("made", "edit", "edits")}


@dataclass
class LimitReached(Exception):
    message: str
    retry_after: int  # seconds until the user can try again

    def __str__(self):
        return self.message


def limits_apply(user) -> bool:
    return settings.PLANNER_MODE == "ai" and not user.is_staff


def per_hour(kind: str) -> int:
    return settings.AI_PLANS_PER_HOUR if kind == "plan" else settings.AI_EDITS_PER_HOUR


def check_limits(user, kind: str) -> None:
    """Raises LimitReached when this user may not start another plan or edit right now."""
    if not limits_apply(user):
        return
    now = timezone.now()

    limit = per_hour(kind)
    if limit:
        recent = AIUsage.objects.filter(user=user, kind=kind, created_at__gt=now - HOUR).order_by("created_at")
        count = recent.count()
        if count >= limit:
            # A slot frees up when the oldest request in the window turns an hour old.
            oldest = recent[count - limit].created_at
            wait = max(1, math.ceil((oldest + HOUR - now).total_seconds()))
            verb, one, many = WORDS[kind]
            raise LimitReached(f"You've {verb} {limit} {one if limit == 1 else many} in the last hour. "
                               f"Try again in {_minutes(wait)}.", wait)

    budget = settings.AI_DAILY_BUDGET_USD
    if budget and spent_today(user) >= budget:
        wait = math.ceil((start_of_today() + dt.timedelta(days=1) - now).total_seconds())
        raise LimitReached(f"You've used today's AI allowance (${budget:.2f}). It resets at midnight.", wait)


def _minutes(seconds: int) -> str:
    minutes = max(1, math.ceil(seconds / 60))
    return "1 minute" if minutes == 1 else f"{minutes} minutes"
