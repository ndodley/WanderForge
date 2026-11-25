"""
The steps (nodes) of the planner graph (Step A4). Each one takes the state and returns what it changes.

    call_model     ask the model for its next move (it must call a tool or the task's final tool)
    run_tools      run get_weather / calculate_budget and send the results back to the model
    validate_plan  check the final answer with the task's validator (e.g. TripPlan: format, days)
    check_budget   add up every activity cost in code; over budget -> send it back to be fixed
    finish         turn the approved answer into the task's result (e.g. the dict the trips app saves)
    nudge          remind the model to use its tools (only if it replied with plain text)

Nodes that depend on the job are built by make_*(task), so one graph serves every AgentTask (task.py).
"""

import json
import logging
import time

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agents.llm.fallback import invoke_with_fallback
from agents.planner.errors import PlannerError
from agents.planner.logging_utils import log_usage, short_args
from agents.planner.prompts import NUDGE_PROMPT, build_budget_fix_prompt
from agents.tools import TOOLS_BY_NAME, compute_budget

from .state import PlannerState
from .task import AgentTask

logger = logging.getLogger(__name__)

MAX_ROUNDS = 8        # caps cost: model calls per job
MAX_BUDGET_FIXES = 2  # times an over-budget answer is sent back before we keep the last one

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


def final_calls(state: PlannerState, task: AgentTask) -> list[dict]:
    return [call for call in last_tool_calls(state) if call["name"] == task.final_tool_name]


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


def make_run_tools(task: AgentTask):
    def run_tools(state: PlannerState) -> dict:
        messages, log = [], []
        for call in last_tool_calls(state):
            if call["name"] == task.final_tool_name:
                continue  # validate_plan handles it
            result = _run_tool(call["name"], call["args"], task)
            log.append({"tool": call["name"], "args": call["args"], "result": result})
            logger.info("Planner round %s: %s(%s)", state["rounds"], call["name"], short_args(call["args"]))
            if isinstance(result, dict) and "error" in result:
                logger.warning("Planner round %s: %s returned an error: %s", state["rounds"], call["name"], result["error"])
            messages.append(ToolMessage(json.dumps(result, default=str), tool_call_id=call["id"]))
        return {"messages": messages, "tool_log": log}

    return run_tools


def make_validate_plan(task: AgentTask):
    def validate_plan(state: PlannerState) -> dict:
        *extra, call = final_calls(state, task)
        # Every tool call needs an answer before the next model call, including duplicate final answers.
        messages = [ToolMessage(f"Ignored: send only one {task.final_tool_name} per turn.", tool_call_id=c["id"])
                    for c in extra]

        answer, problem = task.validate(call["args"], state["req"])
        if answer is None:
            logger.warning("Planner round %s: plan rejected: %s", state["rounds"], problem)
            messages.append(ToolMessage(task.fix_prompt(problem, state["req"]), tool_call_id=call["id"]))
        return {"messages": messages, "answer": answer}

    return validate_plan


def make_check_budget(task: AgentTask):
    def check_budget(state: PlannerState) -> dict:
        """The guaranteed budget check: runs on every valid answer, whether or not the model used calculate_budget."""
        budget = state["req"]["budget"]
        costs = task.budget_costs(state["answer"], state["req"])
        result = compute_budget(costs, budget)
        entry = {"tool": "check_budget", "args": {"costs": costs, "budget": float(budget)}, "result": result}
        logger.info("Planner budget check: %s", result["message"])

        if result["within_budget"]:
            return {"tool_log": [entry]}
        if state["budget_fixes"] >= MAX_BUDGET_FIXES:
            logger.warning("Planner: still over budget after %s fixes; keeping the last plan", MAX_BUDGET_FIXES)
            return {"tool_log": [entry]}

        call = final_calls(state, task)[-1]
        return {
            "tool_log": [entry],
            "answer": None,
            "budget_fixes": state["budget_fixes"] + 1,
            "messages": [ToolMessage((task.budget_fix_prompt or build_budget_fix_prompt)(result), tool_call_id=call["id"])],
        }

    return check_budget


def make_finish(task: AgentTask):
    def finish(state: PlannerState) -> dict:
        logger.info(
            "Planner finished in %s rounds: %s in + %s out tokens total, tools used: %s, models: %s",
            state["rounds"], state["tokens"]["input"], state["tokens"]["output"],
            [t["tool"] for t in state["tool_log"]] or "none", " -> ".join(state["models_used"]),
        )
        result = task.to_result(state["answer"], state["req"], state["tool_log"])
        result["models"] = state["models_used"]  # not saved; shown by plan_trip and in logs
        return {"result": result}

    return finish


def nudge(state: PlannerState) -> dict:
    """Shouldn't happen with tool_choice="any", but if the model replies with text, remind it."""
    return {"messages": [HumanMessage(NUDGE_PROMPT)]}


def _run_tool(name: str, args: dict, task: AgentTask) -> dict:
    """Run one of our tools. Errors go back to the model as data instead of crashing the request."""
    tool = TOOLS_BY_NAME.get(name)
    if tool is None:
        return {"error": f"Unknown tool {name!r}. Available: {', '.join(TOOLS_BY_NAME)}, {task.final_tool_name}"}
    try:
        return tool.invoke(args)
    except Exception as exc:
        logger.warning("Tool %s failed: %s", name, exc)
        return {"error": f"{name} failed: {exc}"}
