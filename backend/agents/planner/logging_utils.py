"""
Logging helpers for the planner: token usage per LLM round and short tool-argument text.
"""

import logging

logger = logging.getLogger(__name__)


def log_usage(label: str, reply, seconds: float, round_number: int, totals: dict) -> None:
    """label is the model that answered, e.g. "openai · gpt-6-luna"."""
    usage = getattr(reply, "usage_metadata", None) or {}
    add_tokens(totals, label, usage.get("input_tokens", 0) or 0, usage.get("output_tokens", 0) or 0)
    logger.info(
        "Planner %s round %s: %s in + %s out tokens, %.1fs",
        label, round_number,
        usage.get("input_tokens", "?"), usage.get("output_tokens", "?"), seconds,
    )


def add_tokens(totals: dict, label: str, tokens_in: int, tokens_out: int) -> None:
    """
    Adds one AI call to the running totals, also per model (Phase 3 cost tracking), e.g.
    {"input": 5601, "output": 912, "by_model": {"openai · gpt-5.4-mini": {"input": 5601, "output": 912}}}
    Per model, because a fallback model can take over halfway and models have different prices.
    """
    totals["input"] = totals.get("input", 0) + tokens_in
    totals["output"] = totals.get("output", 0) + tokens_out
    by_model = totals.setdefault("by_model", {})
    model = by_model.setdefault(label, {"input": 0, "output": 0})
    model["input"] += tokens_in
    model["output"] += tokens_out


def short_args(args: dict, limit: int = 120) -> str:
    """Tool arguments as one short line, e.g. "city='Paris', days=2" (cut at `limit` characters)."""
    text = ", ".join(f"{k}={v!r}" for k, v in args.items())
    return text if len(text) <= limit else text[:limit - 3] + "..."
