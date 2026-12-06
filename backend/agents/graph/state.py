"""
What the planner graph remembers while it runs (Step A4).

Each node receives the current state and returns only the keys it changes; LangGraph merges them.
`messages` and `tool_log` have reducers, so a node returns just the NEW items and LangGraph appends them.
"""

import operator
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage
from langgraph.graph.message import add_messages

from .task import AgentTask


class PlannerState(TypedDict):
    req: dict                                            # the job's input, e.g. the user's trip request
    messages: Annotated[list[AnyMessage], add_messages]  # the conversation with the model
    tool_log: Annotated[list[dict], operator.add]        # every tool call and budget check, with results
    rounds: int                                          # model calls so far
    tokens: dict                                         # running totals: {"input", "output", "by_model"}
    answer: Any | None                                   # a valid final answer (e.g. TripPlan) waiting for, or past, the budget check
    budget_fixes: int                                    # times an answer was sent back for being over budget
    result: dict | None                                  # the final result dict, set by the finish node
    model_index: int                                     # which model in the fallback chain answers now (Step A5)
    models_used: list[str]                               # every model that answered, e.g. ["openai · gpt-6-luna"]


def initial_state(req: dict, task: AgentTask) -> PlannerState:
    return {
        "req": req,
        "messages": [SystemMessage(task.system_prompt), HumanMessage(task.build_user_prompt(req))],
        "tool_log": [],
        "rounds": 0,
        "tokens": {"input": 0, "output": 0, "by_model": {}},
        "answer": None,
        "budget_fixes": 0,
        "result": None,
        "model_index": 0,
        "models_used": [],
    }
