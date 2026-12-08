"""
AI planner: an LLM researches with tools, then returns the itinerary as structured data.

Step A2: structured output (TripPlan).
Step A3: tool calling (get_weather, calculate_budget), with TripPlan as the final answer.
Step A4: the steps run as a LangGraph graph (agents/graph/), which always checks the
plan's budget in code before it is saved.
Step A5: if the main model fails, the next model in PLANNER_FALLBACKS answers (agents/llm/fallback.py).
Step A8: req["user_id"] (set by the API views) adds the traveler's guides to the prompt, and
search_my_guides searches only that traveler's guides.

    call_model -> run_tools -> call_model -> validate_plan -> check_budget -> finish
         ^__________ invalid or over budget: feedback goes back to the model __|
"""

import logging

from django.conf import settings
from langgraph.errors import GraphRecursionError

from agents.llm.fallback import build_chain

from .errors import PlannerError

logger = logging.getLogger(__name__)


def build_ai_plan(req: dict, provider: str | None = None, fallbacks: list[str] | None = None,
                  trace: dict | None = None) -> dict:
    """Plan a new trip. provider and fallbacks override .env (plan_trip --provider / --no-fallback)."""
    from .tasks import CREATE_TRIP

    return run_ai_task(CREATE_TRIP, req, provider, fallbacks, trace)


def stream_ai_task(task, req: dict, provider: str | None = None, fallbacks: list[str] | None = None,
                   trace: dict | None = None):
    """
    Like run_ai_task, but a generator (Step A7): yields live progress events while the agent works,
    then {"type": "result", "result": {...}}. Raises PlannerError if the agent fails.
    """
    from agents.graph import stream_planner_graph

    chain = _build_chain_or_fail(provider, fallbacks)
    try:
        yield from stream_planner_graph(chain, with_guides(req), task, trace=_with_models(trace, chain))
    except GraphRecursionError as exc:  # safety net; MAX_ROUNDS normally stops the graph first
        logger.error("Planner graph hit its step limit: %s", exc)
        raise PlannerError("The AI planner could not build a valid plan. Please try again.") from exc


def with_guides(req: dict) -> dict:
    """Adds req["guides"] (title, destination, pages of the traveler's guides) for the prompt (Step A8)."""
    if "guides" in req:
        return req
    from guides.rag import guide_overview

    return {**req, "guides": guide_overview(req.get("user_id"))}


def _build_chain_or_fail(provider: str | None, fallbacks: list[str] | None):
    provider = provider or settings.PLANNER_PROVIDER
    try:
        chain = build_chain(provider, fallbacks)
    except Exception as exc:  # missing key or model in .env
        logger.error("Planner LLM is not configured: %s", exc)
        raise PlannerError("The AI planner is not configured on the server.") from exc
    logger.info("Planner models: %s", " -> ".join(m.label for m in chain))
    return chain


def run_ai_task(task, req: dict, provider: str | None = None, fallbacks: list[str] | None = None,
                trace: dict | None = None) -> dict:
    """
    Run any AgentTask (CREATE_TRIP, REVISE_TRIP) through the graph with the model fallback chain.
    trace (Phase 3, agents/tracing.py): the run's name, tags and metadata for LangSmith.
    """
    # Imported here, not at the top: agents.graph imports agents.planner, so a top-level import is circular.
    from agents.graph import run_planner_graph

    chain = _build_chain_or_fail(provider, fallbacks)
    try:
        return run_planner_graph(chain, with_guides(req), task, trace=_with_models(trace, chain))
    except GraphRecursionError as exc:  # safety net; MAX_ROUNDS normally stops the graph first
        logger.error("Planner graph hit its step limit: %s", exc)
        raise PlannerError("The AI planner could not build a valid plan. Please try again.") from exc


def _with_models(trace: dict | None, chain) -> dict | None:
    """Adds the model chain to the trace, e.g. tag "openai:gpt-6-luna", so runs can be filtered by model."""
    if not trace:
        return None
    models = [m.label.replace(" · ", ":") for m in chain]
    return {**trace, "tags": [*trace.get("tags", []), models[0]],
            "metadata": {**trace.get("metadata", {}), "model_chain": " -> ".join(models)}}
