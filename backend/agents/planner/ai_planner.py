"""
AI planner: an LLM researches with tools, then returns the itinerary as structured data.

Step A2: structured output (TripPlan).
Step A3: tool calling. The model gets get_weather, calculate_budget and TripPlan as tools
and must call one tool every turn. Our code runs each tool and sends the result back,
until the model calls TripPlan (its final answer):

    model -> get_weather(...)        we run it -> result back to the model
    model -> calculate_budget(...)   we run it -> result back to the model
    model -> TripPlan(...)           checked -> saved (or rejected with feedback)

This loop (model decides, code runs the tool, result goes back) is what makes it an agent.
Step A4 moves the loop into a LangGraph graph.
"""

import json
import logging
import re
import time

from django.conf import settings
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from pydantic import ValidationError

from agents.llm.clients import get_llm, model_name
from agents.tools import TOOLS, TOOLS_BY_NAME

from .errors import PlannerError
from .prompts import NUDGE_PROMPT, SYSTEM_PROMPT, build_fix_prompt, build_user_prompt
from .schemas import TripPlan

logger = logging.getLogger(__name__)

MAX_ROUNDS = 8  # caps cost: weather + budget checks + final plan, with room for one correction
FINAL_TOOL = "TripPlan"

# Removes a leading "Day 1:", "Jan 5:" or "Day 2 - Jan 6:" from day titles; the UI shows those already.
_DAY_PREFIX = re.compile(r"^\s*((day\s*\d+|[A-Z][a-z]{2,8}\.?\s+\d{1,2})\s*[:\-–—]\s*)+", re.IGNORECASE)


def build_ai_plan(req: dict) -> dict:
    provider = settings.PLANNER_PROVIDER
    num_days = req["num_days"]

    try:
        llm = get_llm(provider)
    except Exception as exc:  # missing key or model in .env
        logger.error("Planner LLM is not configured: %s", exc)
        raise PlannerError("The AI planner is not configured on the server.") from exc

    # The model may call our tools or TripPlan; tool_choice="any" means it must call one every turn.
    agent = llm.bind_tools([*TOOLS, TripPlan], tool_choice="any")
    messages = [SystemMessage(SYSTEM_PROMPT), HumanMessage(build_user_prompt(req))]
    tool_log: list[dict] = []
    tokens = {"input": 0, "output": 0}

    for round_number in range(1, MAX_ROUNDS + 1):
        start = time.perf_counter()
        try:
            reply = agent.invoke(messages)
        except Exception as exc:  # timeout, rate limit, invalid key, provider outage...
            logger.exception("Planner LLM call failed (%s)", provider)
            raise PlannerError("The AI planner is unavailable right now. Please try again in a minute.") from exc

        _log_usage(provider, reply, time.perf_counter() - start, round_number, tokens)
        messages.append(reply)

        if not reply.tool_calls:  # shouldn't happen with tool_choice="any", but be safe
            messages.append(HumanMessage(NUDGE_PROMPT))
            continue

        for call in reply.tool_calls:
            if call["name"] == FINAL_TOOL:
                plan, problem = _check_plan(call["args"], num_days)
                if plan is not None:
                    logger.info("Planner finished in %s rounds: %s in + %s out tokens total, tools used: %s",
                                round_number, tokens["input"], tokens["output"],
                                [t["tool"] for t in tool_log] or "none")
                    return _to_plan_dict(plan, req, tool_log)
                logger.warning("Planner round %s: plan rejected: %s", round_number, problem)
                messages.append(ToolMessage(build_fix_prompt(problem, num_days), tool_call_id=call["id"]))
            else:
                result = _run_tool(call["name"], call["args"])
                tool_log.append({"tool": call["name"], "args": call["args"], "result": result})
                logger.info("Planner round %s: %s(%s)", round_number, call["name"], _short(call["args"]))
                if isinstance(result, dict) and "error" in result:
                    logger.warning("Planner round %s: %s returned an error: %s", round_number, call["name"], result["error"])
                messages.append(ToolMessage(json.dumps(result, default=str), tool_call_id=call["id"]))

    raise PlannerError("The AI planner could not build a valid plan. Please try again.")


def _run_tool(name: str, args: dict) -> dict:
    """Run one of our tools. Errors go back to the model as data instead of crashing the request."""
    tool = TOOLS_BY_NAME.get(name)
    if tool is None:
        return {"error": f"Unknown tool {name!r}. Available: {', '.join(TOOLS_BY_NAME)}, {FINAL_TOOL}"}
    try:
        return tool.invoke(args)
    except Exception as exc:
        logger.warning("Tool %s failed: %s", name, exc)
        return {"error": f"{name} failed: {exc}"}


def _check_plan(args: dict, num_days: int) -> tuple[TripPlan | None, str]:
    """Validate the final plan. Returns (plan, "") or (None, problem)."""
    try:
        plan = TripPlan.model_validate(args)
    except ValidationError as exc:
        return None, f"it does not match the TripPlan format ({exc.error_count()} errors: {str(exc)[:300]})"
    if len(plan.days) != num_days:
        return None, f"it has {len(plan.days)} days instead of {num_days}"
    if any(not day.activities for day in plan.days):
        return None, "a day has no activities"
    return plan, ""


def _to_plan_dict(plan: TripPlan, req: dict, tool_log: list[dict]) -> dict:
    """
    Convert the AI's TripPlan into the dict create_trip_from_plan() expects.

    Facts the user gave (destination, dates, travelers, budget, interests) come from
    the request, never from the AI. Text is trimmed to the database column sizes.
    """
    days = []
    for number, day in enumerate(plan.days, start=1):  # renumber 1..N, whatever the AI wrote
        days.append({
            "day_number": number,
            "title": (_DAY_PREFIX.sub("", day.title).strip() or day.title)[:200],
            "notes": day.notes,
            "weather": day.weather[:120],
            "activities": [
                {
                    "time_of_day": activity.time_of_day,
                    "name": activity.name[:200],
                    "description": activity.description,
                    "location": activity.location[:200],
                    "category": activity.category,
                    "estimated_cost": round(activity.estimated_cost, 2),
                }
                for activity in day.activities
            ],
        })

    return {
        "title": plan.title[:200],
        "destination": req["destination"],
        "start_date": req.get("start_date"),
        "travelers": req["travelers"],
        "budget": req["budget"],
        "interests": req.get("interests", ""),
        "summary": plan.summary,
        "days": days,
        "tool_calls": tool_log,  # not saved; shown by plan_trip and in logs
    }


def _log_usage(provider: str, reply, seconds: float, round_number: int, totals: dict) -> None:
    usage = getattr(reply, "usage_metadata", None) or {}
    totals["input"] += usage.get("input_tokens", 0) or 0
    totals["output"] += usage.get("output_tokens", 0) or 0
    logger.info(
        "Planner %s (%s) round %s: %s in + %s out tokens, %.1fs",
        provider, model_name(provider), round_number,
        usage.get("input_tokens", "?"), usage.get("output_tokens", "?"), seconds,
    )


def _short(args: dict) -> str:
    text = ", ".join(f"{k}={v!r}" for k, v in args.items())
    return text if len(text) <= 120 else text[:117] + "..."
