"""
Server-Sent Events (SSE) helpers for live progress (Step A7).

The browser keeps one HTTP response open and Django writes small messages into it as the
agent works. Each message is one line "data: {json}" followed by a blank line:

    data: {"type": "step", "text": "Checked the weather in Rome (forecast): overcast"}

    data: {"type": "done", "trip": {...}}
"""

import json
from collections.abc import Iterable

from django.http import StreamingHttpResponse


def sse(event: dict) -> str:
    """One event in Server-Sent Events format."""
    return f"data: {json.dumps(event, default=str)}\n\n"


def sse_response(events: Iterable[dict]) -> StreamingHttpResponse:
    """Stream events to the browser as they happen."""
    response = StreamingHttpResponse((sse(event) for event in events), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"   # never cache a live stream
    response["X-Accel-Buffering"] = "no"     # tell proxies such as nginx not to hold events back
    return response
