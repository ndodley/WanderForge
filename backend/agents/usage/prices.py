"""
AI prices (Phase 3): US dollars per 1 million tokens, (input, output), standard paid tier.

Update this table when a provider changes its prices or you add a model; the cost of each plan
and edit, the daily allowance and the eval reports all use it.

Checked December 2026:
    OpenAI: developers.openai.com model and pricing pages
    Google: ai.google.dev pricing (as quoted by morphllm.com and benchlm.ai).
            Gemini 3.x Flash prices are "introductory" until Dec 31, 2026 and double on Jan 1, 2027.
"""

import logging
from decimal import Decimal

logger = logging.getLogger(__name__)

PRICES_PER_MILLION: dict[str, tuple[str, str]] = {
    "gpt-6-luna": ("0.10", "0.50"),
    "gpt-5.4-mini": ("0.75", "4.50"),
    "gemini-3.8-flash": ("0.75", "3.75"),
    "gemini-3.6-flash": ("0.75", "3.75"),
}

# A model missing from the table is priced like the most expensive one, so the daily allowance stays safe.
UNKNOWN_PRICE = max(PRICES_PER_MILLION.values(), key=lambda p: Decimal(p[0]) + Decimal(p[1]))
MILLION = Decimal(1_000_000)


def model_of(label: str) -> str:
    """ "openai · gpt-5.4-mini" -> "gpt-5.4-mini" (labels come from the planner's model chain)."""
    return label.split(" · ")[-1].strip()


def price_of(model: str) -> tuple[Decimal, Decimal]:
    price = PRICES_PER_MILLION.get(model)
    if price is None:
        logger.warning("No price for model %r in agents/usage/prices.py; using the highest known price", model)
        price = UNKNOWN_PRICE
    return Decimal(price[0]), Decimal(price[1])


def cost_of(tokens: dict) -> Decimal:
    """
    Estimated cost of one run from its token counts per model, e.g.
    {"by_model": {"openai · gpt-5.4-mini": {"input": 5601, "output": 912}}} -> Decimal("0.008305")
    """
    total = Decimal(0)
    for label, counts in (tokens.get("by_model") or {}).items():
        price_in, price_out = price_of(model_of(label))
        total += Decimal(counts.get("input", 0)) * price_in / MILLION
        total += Decimal(counts.get("output", 0)) * price_out / MILLION
    return total.quantize(Decimal("0.000001"))
