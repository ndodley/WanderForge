"""
Entry point for planning a trip. The API view and the plan_trip command call build_plan().
Follow-up edits (Step A6) call revise_plan().
Live progress (Step A7): stream_plan() / stream_revision() yield events while the agent works.

PLANNER_MODE in .env chooses how:
- "ai"   (default): an LLM writes the itinerary (ai_planner.py).
- "stub": instant, free placeholder plan (stub_planner.py).

Either way the input (req) and the output (plan dict) have the same shape, so the
view, the database and the React pages do not change.
"""

from django.conf import settings

from .ai_planner import build_ai_plan, run_ai_task, stream_ai_task
from .errors import PlannerError
from .stub_planner import build_stub_plan


def build_plan(req: dict, mode: str | None = None, provider: str | None = None,
               fallbacks: list[str] | None = None, trace: dict | None = None) -> dict:
    """
    mode, provider and fallbacks override .env (used by plan_trip for testing).
    trace: name, tags and metadata for the LangSmith recording (Phase 3, agents/tracing.py).
    """
    mode = mode or settings.PLANNER_MODE
    if mode == "stub":
        return build_stub_plan(req)
    return build_ai_plan(req, provider, fallbacks, trace)


def revise_plan(req: dict, mode: str | None = None, provider: str | None = None,
                fallbacks: list[str] | None = None, trace: dict | None = None) -> dict:
    """
    Change part of a saved trip (Step A6). req = the saved trip + "instruction", e.g. "Make day 2 cheaper".
    Returns {"changed_days", "change_summary", "summary", "days"} for trips.services.apply_revision().
    """
    mode = mode or settings.PLANNER_MODE
    if mode == "stub":
        raise PlannerError("Editing a trip needs the AI planner (set PLANNER_MODE=ai).")
    from .tasks import REVISE_TRIP

    return run_ai_task(REVISE_TRIP, req, provider, fallbacks, trace)


def stream_plan(req: dict, mode: str | None = None, provider: str | None = None,
                fallbacks: list[str] | None = None, trace: dict | None = None):
    """Generator version of build_plan(): progress events, then {"type": "result", "result": plan}."""
    mode = mode or settings.PLANNER_MODE
    if mode == "stub":
        yield {"type": "step", "text": "Using the stub planner (no AI)"}
        yield {"type": "result", "result": build_stub_plan(req)}
        return
    from .tasks import CREATE_TRIP

    yield from stream_ai_task(CREATE_TRIP, req, provider, fallbacks, trace)


def stream_revision(req: dict, mode: str | None = None, provider: str | None = None,
                    fallbacks: list[str] | None = None, trace: dict | None = None):
    """Generator version of revise_plan(): progress events, then {"type": "result", "result": revision}."""
    mode = mode or settings.PLANNER_MODE
    if mode == "stub":
        raise PlannerError("Editing a trip needs the AI planner (set PLANNER_MODE=ai).")
    from .tasks import REVISE_TRIP

    yield from stream_ai_task(REVISE_TRIP, req, provider, fallbacks, trace)
