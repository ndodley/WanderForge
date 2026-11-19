"""
Logging helpers for the planner: token usage per LLM round and short tool-argument text.
"""

import logging

from agents.llm.clients import model_name

logger = logging.getLogger(__name__)


def log_usage(provider: str, reply, seconds: float, round_number: int, totals: dict) -> None:
    usage = getattr(reply, "usage_metadata", None) or {}
    totals["input"] += usage.get("input_tokens", 0) or 0
    totals["output"] += usage.get("output_tokens", 0) or 0
    logger.info(
        "Planner %s (%s) round %s: %s in + %s out tokens, %.1fs",
        provider, model_name(provider), round_number,
        usage.get("input_tokens", "?"), usage.get("output_tokens", "?"), seconds,
    )


def short_args(args: dict, limit: int = 120) -> str:
    """Tool arguments as one short line, e.g. "city='Paris', days=2" (cut at `limit` characters)."""
    text = ", ".join(f"{k}={v!r}" for k, v in args.items())
    return text if len(text) <= limit else text[:limit - 3] + "..."
