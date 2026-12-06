"""What GET /api/agents/usage/ returns: today's use and what's left (Phase 3)."""

from django.conf import settings
from django.utils import timezone

from agents.models import AIUsage

from .limits import HOUR, limits_apply, per_hour
from .tracking import spent_today, start_of_today


def usage_summary(user) -> dict:
    """
    e.g. {"limited": true, "today": {"plans": 3, "edits": 2, "cost": 0.0412},
          "hour": {"plans": 1, "edits": 2}, "limits": {"plans_per_hour": 10, "edits_per_hour": 30, "daily_budget": 1.0}}
    """
    now = timezone.now()
    mine = AIUsage.objects.filter(user=user)
    today, hour = mine.filter(created_at__gte=start_of_today()), mine.filter(created_at__gt=now - HOUR)
    return {
        "limited": limits_apply(user),
        "today": {"plans": today.filter(kind="plan").count(), "edits": today.filter(kind="edit").count(),
                  "cost": round(float(spent_today(user)), 4)},
        "hour": {"plans": hour.filter(kind="plan").count(), "edits": hour.filter(kind="edit").count()},
        "limits": {"plans_per_hour": per_hour("plan"), "edits_per_hour": per_hour("edit"),
                   "daily_budget": float(settings.AI_DAILY_BUDGET_USD)},
    }
