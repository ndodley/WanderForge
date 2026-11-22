"""
Entry point for planning a trip. The API view and the plan_trip command call build_plan().

PLANNER_MODE in .env chooses how:
- "ai"   (default): an LLM writes the itinerary (ai_planner.py).
- "stub": instant, free placeholder plan (stub_planner.py).

Either way the input (req) and the output (plan dict) have the same shape, so the
view, the database and the React pages do not change.
"""

from django.conf import settings

from .ai_planner import build_ai_plan
from .stub_planner import build_stub_plan


def build_plan(req: dict, mode: str | None = None, provider: str | None = None,
               fallbacks: list[str] | None = None) -> dict:
    """mode, provider and fallbacks override .env (used by plan_trip for testing)."""
    mode = mode or settings.PLANNER_MODE
    if mode == "stub":
        return build_stub_plan(req)
    return build_ai_plan(req, provider, fallbacks)
