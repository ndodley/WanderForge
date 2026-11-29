"""
Live progress (Step A7): graph nodes call emit() to report what the agent is doing.

When the graph runs with streaming (stream_planner_graph), each event goes to the browser
as it happens, e.g. {"type": "step", "text": "Checked the weather in Rome: overcast"}.
When it runs normally (plan_trip, revise_trip, the non-streaming API), emit() does nothing.
"""

from langgraph.config import get_stream_writer


def emit(text: str, kind: str = "step") -> None:
    """kind: "step" (normal progress) or "warning" (something went wrong, but the agent keeps going)."""
    try:
        writer = get_stream_writer()
    except RuntimeError:  # called outside a running graph
        return
    writer({"type": kind, "text": text})


def model_short_name(label: str) -> str:
    """"openai · gpt-6-luna" -> "gpt-6-luna"."""
    return label.split(" · ")[-1]
