"""
The steps (nodes) of the planner graph (Step A4). Each one takes the state and returns what it changes.

    call_model     ask the model for its next move (it must call a tool or TripPlan)
    run_tools      run get_weather / calculate_budget and send the results back to the model
    validate_plan  check the TripPlan the model returned (format, number of days, no empty days)
    check_budget   add up every activity cost in code; over budget -> send it back to be fixed
    finish         turn the approved plan into the dict the trips app saves
    nudge          remind the model to use its tools (only if it replied with plain text)
"""

import json
import logging
import time

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agents.llm.fallback import invoke_with_fallback
from agents.planner.converters import to_plan_dict
from agents.planner.errors import PlannerError
from agents.planner.logging_utils import log_usage, short_args
from agents.planner.prompts import NUDGE_PROMPT, build_budget_fix_prompt, build_fix_prompt
from agents.planner.validation import check_plan
from agents.tools import TOOLS_BY_NAME, compute_budget

from .state import PlannerState

logger = logging.getLogger(__name__)

MAX_ROUNDS = 8        # caps cost: model calls per plan
MAX_BUDGET_FIXES = 2  # times an over-budget plan is sent back before we keep the last one
FINAL_TOOL = "TripPlan"

# Node names (used by edges.py and build.py)
CALL_MODEL = "call_model"
RUN_TOOLS = "run_tools"
VALIDATE_PLAN = "validate_plan"
CHECK_BUDGET = "check_budget"
FINISH = "finish"
NUDGE = "nudge"


def last_tool_calls(state: PlannerState) -> list[dict]:
    """Tool calls in the model's latest reply (later messages may be our ToolMessages)."""
    for message in reversed(state["messages"]):
        if isinstance(message, AIMessage):
            return message.tool_calls
    return []


def final_calls(state: PlannerState) -> list[dict]:
    return [call for call in last_tool_calls(state) if call["name"] == FINAL_TOOL]


def make_call_model(agents: list[tuple[str, object]]):
    """
    call_model needs the LLMs, so build.py creates it with them already bound to the tools.
    agents = [(label, agent), ...]: the main model first, then the fallbacks (Step A5).
    """

    def call_model(state: PlannerState) -> dict:
        round_number = state["rounds"] + 1
        if round_number > MAX_ROUNDS:
            logger.warning("Planner gave up after %s rounds without an approved plan", MAX_ROUNDS)
            raise PlannerError("The AI planner could not build a valid plan. Please try again.")

        start = time.perf_counter()
        try:
            # Starts with the model that answered last time, so after a switch we don't retry the failed one.
            reply, index = invoke_with_fallback(agents, state["messages"], start=state["model_index"])
        except Exception as exc:  # every model failed: outage, rate limit, invalid key...
            logger.error("Planner: every model failed; last error: %s", exc)
            raise PlannerError("The AI planner is unavailable right now. Please try again in a minute.") from exc

        label = agents[index][0]
        tokens = dict(state["tokens"])
        log_usage(label, reply, time.perf_counter() - start, round_number, tokens)
        models_used = state["models_used"] if label in state["models_used"] else [*state["models_used"], label]
        return {"messages": [reply], "rounds": round_number, "tokens": tokens,
                "model_index": index, "models_used": models_used}

    return call_model


def run_tools(state: PlannerState) -> dict:
    messages, log = [], []
    for call in last_tool_calls(state):
        if call["name"] == FINAL_TOOL:
            continue  # validate_plan handles it
        result = _run_tool(call["name"], call["args"])
        log.append({"tool": call["name"], "args": call["args"], "result": result})
        logger.info("Planner round %s: %s(%s)", state["rounds"], call["name"], short_args(call["args"]))
        if isinstance(result, dict) and "error" in result:
            logger.warning("Planner round %s: %s returned an error: %s", state["rounds"], call["name"], result["error"])
        messages.append(ToolMessage(json.dumps(result, default=str), tool_call_id=call["id"]))
    return {"messages": messages, "tool_log": log}


def validate_plan(state: PlannerState) -> dict:
    num_days = state["req"]["num_days"]
    *extra, call = final_calls(state)
    # Every tool call needs an answer before the next model call, including duplicate TripPlans.
    messages = [ToolMessage("Ignored: send only one TripPlan per turn.", tool_call_id=c["id"]) for c in extra]

    plan, problem = check_plan(call["args"], num_days)
    if plan is None:
        logger.warning("Planner round %s: plan rejected: %s", state["rounds"], problem)
        messages.append(ToolMessage(build_fix_prompt(problem, num_days), tool_call_id=call["id"]))
    return {"messages": messages, "plan": plan}


def check_budget(state: PlannerState) -> dict:
    """The guaranteed budget check: runs on every valid plan, whether or not the model used calculate_budget."""
    budget = state["req"]["budget"]
    costs = [activity.estimated_cost for day in state["plan"].days for activity in day.activities]
    result = compute_budget(costs, budget)
    entry = {"tool": "check_budget", "args": {"costs": costs, "budget": float(budget)}, "result": result}
    logger.info("Planner budget check: %s", result["message"])

    if result["within_budget"]:
        return {"tool_log": [entry]}
    if state["budget_fixes"] >= MAX_BUDGET_FIXES:
        logger.warning("Planner: still over budget after %s fixes; keeping the last plan", MAX_BUDGET_FIXES)
        return {"tool_log": [entry]}

    call = final_calls(state)[-1]
    return {
        "tool_log": [entry],
        "plan": None,
        "budget_fixes": state["budget_fixes"] + 1,
        "messages": [ToolMessage(build_budget_fix_prompt(result), tool_call_id=call["id"])],
    }


def finish(state: PlannerState) -> dict:
    logger.info(
        "Planner finished in %s rounds: %s in + %s out tokens total, tools used: %s, models: %s",
        state["rounds"], state["tokens"]["input"], state["tokens"]["output"],
        [t["tool"] for t in state["tool_log"]] or "none", " -> ".join(state["models_used"]),
    )
    result = to_plan_dict(state["plan"], state["req"], state["tool_log"])
    result["models"] = state["models_used"]  # not saved; shown by plan_trip and in logs
    return {"result": result}


def nudge(state: PlannerState) -> dict:
    """Shouldn't happen with tool_choice="any", but if the model replies with text, remind it."""
    return {"messages": [HumanMessage(NUDGE_PROMPT)]}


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
