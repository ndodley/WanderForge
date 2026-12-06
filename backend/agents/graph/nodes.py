"""
The steps (nodes) of the planner graph (Step A4). Each one takes the state and returns what it changes.

    call_model     ask the model for its next move (it must call a tool or the task's final tool)
    run_tools      run get_weather / calculate_budget / search_my_guides and send the results back to the model
    validate_plan  check the final answer with the task's validator (e.g. TripPlan: format, days)
    check_budget   add up every activity cost in code; over budget -> send it back to be fixed
    finish         turn the approved answer into the task's result (e.g. the dict the trips app saves)
    nudge          remind the model to use its tools (only if it replied with plain text)

Nodes that depend on the job are built by make_*(task), so one graph serves every AgentTask (task.py).
Since Step A7 each node also reports live progress with emit() (progress.py).
Since Step A8 tools receive the traveler's user_id from the request (not from the AI), so
search_my_guides only searches that traveler's guides.
"""

import copy
import json
import logging
import time

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agents.llm.fallback import invoke_with_fallback
from agents.planner.errors import PlannerError
from agents.planner.logging_utils import log_usage, short_args
from agents.planner.prompts import NUDGE_PROMPT, build_budget_fix_prompt
from agents.tools import TOOLS_BY_NAME, compute_budget

from .progress import emit, model_short_name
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

        emit(f"Asking {model_short_name(agents[state['model_index']][0])} (round {round_number})")
        start = time.perf_counter()
        try:
            # Starts with the model that answered last time, so after a switch we don't retry the failed one.
            reply, index = invoke_with_fallback(agents, state["messages"], start=state["model_index"],
                                                on_failure=_report_model_failure)
        except Exception as exc:  # every model failed: outage, rate limit, invalid key...
            logger.error("Planner: every model failed; last error: %s", exc)
            raise PlannerError("The AI planner is unavailable right now. Please try again in a minute.") from exc

        label = agents[index][0]
        tokens = copy.deepcopy(state["tokens"])  # deep: "by_model" holds nested counts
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
            result = _run_tool(call["name"], call["args"], task, user_id=state["req"].get("user_id"))
            log.append({"tool": call["name"], "args": call["args"], "result": result})
            logger.info("Planner round %s: %s(%s)", state["rounds"], call["name"], short_args(call["args"]))
            if isinstance(result, dict) and "error" in result:
                logger.warning("Planner round %s: %s returned an error: %s", state["rounds"], call["name"], result["error"])
            messages.append(ToolMessage(json.dumps(result, default=str), tool_call_id=call["id"]))
            _report_tool(call["name"], call["args"], result)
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
            emit(f"The answer had a problem ({problem[:80]}); asking the AI to fix it", "warning")
            messages.append(ToolMessage(task.fix_prompt(problem, state["req"]), tool_call_id=call["id"]))
        elif task.describe_answer:
            emit(task.describe_answer(answer))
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
            emit(f"Budget check passed: ${result['total']:,.0f} of ${result['budget']:,.0f} (${result['remaining']:,.0f} left)")
            return {"tool_log": [entry]}
        over = f"${-result['remaining']:,.0f} over the ${result['budget']:,.0f} budget"
        if state["budget_fixes"] >= MAX_BUDGET_FIXES:
            logger.warning("Planner: still over budget after %s fixes; keeping the last plan", MAX_BUDGET_FIXES)
            emit(f"Still {over} after {MAX_BUDGET_FIXES} tries; keeping this version", "warning")
            return {"tool_log": [entry]}
        emit(f"{over}; asking the AI to make it cheaper", "warning")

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
        result["tokens"] = state["tokens"]       # not saved; used by the evals (Phase 3)
        return {"result": result}

    return finish


def nudge(state: PlannerState) -> dict:
    """Shouldn't happen with tool_choice="any", but if the model replies with text, remind it."""
    emit("The AI answered in plain text; reminding it to use its tools", "warning")
    return {"messages": [HumanMessage(NUDGE_PROMPT)]}


def _report_model_failure(label: str, reason: str, next_label: str | None) -> None:
    """Live progress for the model fallback chain (Step A5)."""
    name = model_short_name(label)
    if next_label:
        emit(f"{name} failed ({reason}); switching to {model_short_name(next_label)}", "warning")
    else:
        emit(f"{name} failed ({reason}); no backup model left", "warning")


def _report_tool(name: str, args: dict, result) -> None:
    """One short live-progress line per tool call."""
    if isinstance(result, dict) and "error" in result:
        emit(f"{name} didn't work ({str(result['error'])[:80]}); the AI will continue without it", "warning")
    elif name == "get_weather" and isinstance(result, dict):
        conditions = list(dict.fromkeys(day["conditions"] for day in result.get("days", [])))
        kind = "typical weather from last year" if result.get("source") == "archive" else "forecast"
        emit(f"Checked the weather in {args.get('city', 'the destination')} ({kind}): {', '.join(conditions) or 'no data'}")
    elif name == "search_my_guides" and isinstance(result, dict):
        emit(_describe_guide_search(args.get("query", ""), result.get("results", [])))
    elif name == "calculate_budget" and isinstance(result, dict):
        status = "within budget" if result.get("within_budget") else "over budget"
        emit(f"Added up the costs: ${result.get('total', 0):,.0f} of ${result.get('budget', 0):,.0f} ({status})")
    else:
        emit(f"Ran {name}")


def _describe_guide_search(query: str, results: list[dict]) -> str:
    """'Searched your guides for "quiet temples": 3 passages (Kyoto Wikivoyage p. 5, 12)'."""
    query = _shorten(query)
    if not results:
        return f'Searched your guides for "{query}": nothing relevant'
    pages: dict[str, list[str]] = {}
    for hit in results:
        pages.setdefault(hit["guide"], [])
        if str(hit["page"]) not in pages[hit["guide"]]:
            pages[hit["guide"]].append(str(hit["page"]))
    where = "; ".join(f"{guide} p. {', '.join(numbers)}" for guide, numbers in pages.items())
    return f'Searched your guides for "{query}": {len(results)} passages ({where})'


def _shorten(text: str, limit: int = 60) -> str:
    """Cuts long text at a word and adds "…", e.g. "Kyoto temples and shrines worth visiting, opening days and…"."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _run_tool(name: str, args: dict, task: AgentTask, user_id: int | None = None) -> dict:
    """
    Run one of our tools. Errors go back to the model as data instead of crashing the request.
    user_id travels in the run's config, so tools like search_my_guides know whose data to use.
    """
    tool = TOOLS_BY_NAME.get(name)
    if tool is None:
        return {"error": f"Unknown tool {name!r}. Available: {', '.join(TOOLS_BY_NAME)}, {task.final_tool_name}"}
    try:
        return tool.invoke(args, config={"configurable": {"user_id": user_id}})
    except Exception as exc:
        logger.warning("Tool %s failed: %s", name, exc)
        return {"error": f"{name} failed: {exc}"}
