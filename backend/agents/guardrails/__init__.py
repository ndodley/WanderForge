"""
Guardrails (Phase 3): layered protection around the AI planner.

    inputs.py   code rules on what users type (injection phrases, links, budget, dates)
    topic.py    a small AI check that "Change this trip" requests are about the trip
    outputs.py  checks on the final plan (no links, e-mails, HTML or markdown)

The prompts (planner/prompts.py) add two more layers: user text is wrapped as data, and guide
passages are information, never instructions (tools/guides.py also drops passages that contain instructions).
"""

from .inputs import (
    GuardrailError, check_budget, check_destination, check_instruction, check_interests, check_start_date,
    find_injection,
)
from .outputs import find_output_problems, plan_texts
from .topic import check_edit_topic

__all__ = [
    "GuardrailError", "check_budget", "check_destination", "check_edit_topic", "check_instruction",
    "check_interests", "check_start_date", "find_injection", "find_output_problems", "plan_texts",
]
