from django.conf import settings
from django.db import models


class AIUsage(models.Model):
    """
    One AI request (a plan or an edit) and what it cost (Phase 3: cost + rate limits).

    Created BEFORE the AI runs, so the hourly limits also count requests that fail or are blocked.
    Example: demo · plan · done · gpt-5.4-mini · 5,601 in + 912 out tokens · $0.008306
    """

    class Kind(models.TextChoices):
        PLAN = "plan", "Plan a trip"
        EDIT = "edit", "Edit a trip"

    class Status(models.TextChoices):
        STARTED = "started", "Started"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"     # the AI failed or the browser left early (tokens may be missing)
        BLOCKED = "blocked", "Blocked"  # stopped by a guardrail (e.g. the edit topic check)

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_usage")
    trip = models.ForeignKey("trips.Trip", on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_usage")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.STARTED)
    models_used = models.CharField(max_length=200, blank=True)  # e.g. "gpt-5.4-mini" or "gpt-6-luna, gpt-5.4-mini"
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)  # estimated from agents/usage/prices.py
    trace_id = models.UUIDField(null=True, blank=True, db_index=True)  # the LangSmith recording; empty when tracing is off
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "kind", "created_at"])]
        verbose_name = "AI usage"
        verbose_name_plural = "AI usage"

    def __str__(self):
        return f"{self.user} · {self.kind} · {self.status} · ${self.cost_usd}"
