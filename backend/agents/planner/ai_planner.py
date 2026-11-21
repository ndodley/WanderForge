"""
AI planner: an LLM researches with tools, then returns the itinerary as structured data.

Step A2: structured output (TripPlan).
Step A3: tool calling (get_weather, calculate_budget), with TripPlan as the final answer.
Step A4: the steps run as a LangGraph graph (agents/graph/), which always checks the
plan's budget in code before it is saved:

    call_model -> run_tools -> call_model -> validate_plan -> check_budget -> finish
         ^__________ invalid or over budget: feedback goes back to the model __|
"""

import logging

from django.conf import settings
from langgraph.errors import GraphRecursionError

from agents.llm.clients import get_llm

from .errors import PlannerError

logger = logging.getLogger(__name__)


def build_ai_plan(req: dict) -> dict:
    # Imported here, not at the top: agents.graph imports agents.planner, so a top-level import is circular.
    from agents.graph import run_planner_graph

    provider = settings.PLANNER_PROVIDER

    try:
        llm = get_llm(provider)
    except Exception as exc:  # missing key or model in .env
        logger.error("Planner LLM is not configured: %s", exc)
        raise PlannerError("The AI planner is not configured on the server.") from exc

    try:
        return run_planner_graph(llm, provider, req)
    except GraphRecursionError as exc:  # safety net; MAX_ROUNDS normally stops the graph first
        logger.error("Planner graph hit its step limit: %s", exc)
        raise PlannerError("The AI planner could not build a valid plan. Please try again.") from exc
