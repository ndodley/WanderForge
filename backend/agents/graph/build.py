"""
Wires the planner nodes and edges into a LangGraph graph (Step A4).

    START -> call_model -+-> run_tools -----> call_model (or validate_plan if the final tool was also called)
                         +-> validate_plan -> check_budget -> finish -> END
                         +-> nudge -> call_model     (invalid or over-budget answers go back to call_model)

The same graph serves every AgentTask (task.py); the task decides the final tool, the
validation and the result. `python manage.py show_graph` prints this graph as a Mermaid diagram.
"""

from langgraph.graph import END, START, StateGraph

from agents.llm.fallback import ModelOption
from agents.tracing import with_trace
from agents.tools import TOOLS

from .edges import after_budget, after_validate, make_after_model, make_after_tools
from .nodes import (
    CALL_MODEL, CHECK_BUDGET, FINISH, NUDGE, RUN_TOOLS, VALIDATE_PLAN,
    make_call_model, make_check_budget, make_finish, make_run_tools, make_validate_plan, nudge,
)
from .state import PlannerState, initial_state
from .task import AgentTask

RECURSION_LIMIT = 40  # LangGraph's safety cap on node steps; MAX_ROUNDS normally stops first


def build_planner_graph(chain: list[ModelOption] | None = None, task: AgentTask | None = None):
    """
    Compile the graph for one task (default: CREATE_TRIP).
    chain = main model + fallbacks (llm/fallback.py); None only draws it (show_graph).
    """
    if task is None:
        from agents.planner.tasks import CREATE_TRIP  # imported here: agents.planner imports agents.graph
        task = CREATE_TRIP

    # Each model may call our tools or the final tool; tool_choice="any" means it must call one every turn.
    agents = [(m.label, m.llm.bind_tools([*TOOLS, task.final_tool], tool_choice="any")) for m in chain or []]

    graph = StateGraph(PlannerState)
    graph.add_node(CALL_MODEL, make_call_model(agents))
    graph.add_node(RUN_TOOLS, make_run_tools(task))
    graph.add_node(VALIDATE_PLAN, make_validate_plan(task))
    graph.add_node(CHECK_BUDGET, make_check_budget(task))
    graph.add_node(FINISH, make_finish(task))
    graph.add_node(NUDGE, nudge)

    graph.add_edge(START, CALL_MODEL)
    graph.add_conditional_edges(CALL_MODEL, make_after_model(task), [RUN_TOOLS, VALIDATE_PLAN, NUDGE])
    graph.add_conditional_edges(RUN_TOOLS, make_after_tools(task), [VALIDATE_PLAN, CALL_MODEL])
    graph.add_conditional_edges(VALIDATE_PLAN, after_validate, [CHECK_BUDGET, CALL_MODEL])
    graph.add_conditional_edges(CHECK_BUDGET, after_budget, [FINISH, CALL_MODEL])
    graph.add_edge(NUDGE, CALL_MODEL)
    graph.add_edge(FINISH, END)
    return graph.compile()


def stream_planner_graph(chain: list[ModelOption], req: dict, task: AgentTask | None = None,
                         trace: dict | None = None):
    """
    Like run_planner_graph, but a generator (Step A7): yields each progress event from emit()
    while the graph runs, e.g. {"type": "step", "text": "..."}, then {"type": "result", "result": {...}}.
    """
    if task is None:
        from agents.planner.tasks import CREATE_TRIP
        task = CREATE_TRIP
    graph = build_planner_graph(chain, task)
    final_state = None
    config = with_trace({"recursion_limit": RECURSION_LIMIT}, trace)
    for mode, chunk in graph.stream(initial_state(req, task), config, stream_mode=["custom", "values"]):
        if mode == "custom":
            yield chunk              # a progress event from emit()
        else:
            final_state = chunk      # the full state after each step; the last one is the final state
    yield {"type": "result", "result": final_state["result"]}


def run_planner_graph(chain: list[ModelOption], req: dict, task: AgentTask | None = None,
                      trace: dict | None = None) -> dict:
    """
    Run the graph for one request and return the task's result (default task: CREATE_TRIP).
    trace (Phase 3): the LangSmith run name, tags and metadata from agents/tracing.py.
    """
    if task is None:
        from agents.planner.tasks import CREATE_TRIP
        task = CREATE_TRIP
    graph = build_planner_graph(chain, task)
    final_state = graph.invoke(initial_state(req, task), with_trace({"recursion_limit": RECURSION_LIMIT}, trace))
    return final_state["result"]
