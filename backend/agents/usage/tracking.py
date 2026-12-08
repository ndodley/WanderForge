"""
Usage log (Phase 3): one AIUsage row per plan or edit, with its tokens and estimated cost.

    usage = start_usage(user, "plan")            # before the AI runs (counts toward the hourly limit)
    add_usage(usage, plan["tokens"])             # tokens per model -> cost
    finish_usage(usage, "done", trip=trip)
"""

import datetime as dt
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from agents.models import AIUsage
from agents.tracing import new_trace_id

from .prices import cost_of, model_of


def start_usage(user, kind: str, trip=None) -> AIUsage:
    """Also picks the id the run's LangSmith recording will get, when tracing is on (agents/tracing.py)."""
    return AIUsage.objects.create(user=user, kind=kind, trip=trip, trace_id=new_trace_id())


def add_usage(usage: AIUsage, tokens: dict | None) -> None:
    """Adds a run's tokens and cost (an edit adds the topic check first, then the agent)."""
    if not tokens:
        return
    usage.input_tokens += tokens.get("input", 0)
    usage.output_tokens += tokens.get("output", 0)
    usage.cost_usd += cost_of(tokens)
    names = [n for n in usage.models_used.split(", ") if n]
    for label in tokens.get("by_model") or {}:
        if model_of(label) not in names:
            names.append(model_of(label))
    usage.models_used = ", ".join(names)[:200]
    usage.save(update_fields=["input_tokens", "output_tokens", "cost_usd", "models_used"])


def finish_usage(usage: AIUsage, status: str, trip=None) -> None:
    usage.status = status
    fields = ["status"]
    if trip is not None:
        usage.trip = trip
        fields.append("trip")
    usage.save(update_fields=fields)


def start_of_today() -> dt.datetime:
    """Midnight in the server's time zone (TIME_ZONE in settings): the daily allowance resets then."""
    return timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)


def spent_today(user) -> Decimal:
    total = AIUsage.objects.filter(user=user, created_at__gte=start_of_today()).aggregate(s=Sum("cost_usd"))["s"]
    return total or Decimal(0)
