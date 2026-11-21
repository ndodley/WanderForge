"""
Wires the planner nodes and edges into a LangGraph graph (Step A4).

    START -> call_model -+-> run_tools -----> call_model (or validate_plan if TripPlan was also called)
                         +-> validate_plan -> check_budget -> finish -> END
                         +-> nudge -> call_model     (invalid or over-budget plans go back to call_model)

`python manage.py show_graph` prints this graph as a Mermaid diagram.
"""

from langgraph.graph import END, START, StateGraph

from agents.planner.schemas import TripPlan
from agents.tools import TOOLS

from .edges import after_budget, after_model, after_tools, after_validate
from .nodes import (
    CALL_MODEL, CHECK_BUDGET, FINISH, NUDGE, RUN_TOOLS, VALIDATE_PLAN,
    check_budget, finish, make_call_model, nudge, run_tools, validate_plan,
)
from .state import PlannerState, initial_state

RECURSION_LIMIT = 40  # LangGraph's safety cap on node steps; MAX_ROUNDS normally stops first


def build_planner_graph(llm=None, provider: str = "openai"):
    """Compile the graph. Pass llm=None to only draw it (show_graph)."""
    # The model may call our tools or TripPlan; tool_choice="any" means it must call one every turn.
    agent = llm.bind_tools([*TOOLS, TripPlan], tool_choice="any") if llm is not None else None

    graph = StateGraph(PlannerState)
    graph.add_node(CALL_MODEL, make_call_model(agent, provider))
    graph.add_node(RUN_TOOLS, run_tools)
    graph.add_node(VALIDATE_PLAN, validate_plan)
    graph.add_node(CHECK_BUDGET, check_budget)
    graph.add_node(FINISH, finish)
    graph.add_node(NUDGE, nudge)

    graph.add_edge(START, CALL_MODEL)
    graph.add_conditional_edges(CALL_MODEL, after_model, [RUN_TOOLS, VALIDATE_PLAN, NUDGE])
    graph.add_conditional_edges(RUN_TOOLS, after_tools, [VALIDATE_PLAN, CALL_MODEL])
    graph.add_conditional_edges(VALIDATE_PLAN, after_validate, [CHECK_BUDGET, CALL_MODEL])
    graph.add_conditional_edges(CHECK_BUDGET, after_budget, [FINISH, CALL_MODEL])
    graph.add_edge(NUDGE, CALL_MODEL)
    graph.add_edge(FINISH, END)
    return graph.compile()


def run_planner_graph(llm, provider: str, req: dict) -> dict:
    """Run the graph for one trip request and return the final plan dict."""
    graph = build_planner_graph(llm, provider)
    final_state = graph.invoke(initial_state(req), {"recursion_limit": RECURSION_LIMIT})
    return final_state["result"]
