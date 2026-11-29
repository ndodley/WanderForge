"""
AgentTask: what one kind of agent job needs from the shared graph.

The graph's steps (ask the AI, run tools, validate, check the budget, finish) are the same for every
job. A task fills in the parts that differ, so new jobs reuse the graph instead of copying it:

    CREATE_TRIP (planner/tasks.py)   final answer TripPlan,   checked with check_plan, saved with to_plan_dict
    REVISE_TRIP (Step A6)            final answer a revision of some days, merged into the saved trip
"""

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel


@dataclass(frozen=True)
class AgentTask:
    name: str                                            # e.g. "create_trip", shown in logs
    final_tool: type[BaseModel]                          # the schema the model calls to finish, e.g. TripPlan
    system_prompt: str                                   # the AI's instructions for this job
    build_user_prompt: Callable[[dict], str]             # req -> the first user message
    validate: Callable[[dict, dict], tuple[Any, str]]    # (tool args, req) -> (answer, "") or (None, problem)
    fix_prompt: Callable[[str, dict], str]               # (problem, req) -> message asking the model to fix it
    budget_costs: Callable[[Any, dict], list[float]]     # (answer, req) -> every activity cost in the final trip
    to_result: Callable[[Any, dict, list[dict]], dict]   # (answer, req, tool_log) -> the result dict
    budget_fix_prompt: Callable[[dict], str] | None = None  # budget result -> "over budget" message (default: TripPlan wording)
    describe_answer: Callable[[Any], str] | None = None     # valid answer -> live progress text, e.g. "Plan ready: 2 days"

    @property
    def final_tool_name(self) -> str:
        return self.final_tool.__name__
