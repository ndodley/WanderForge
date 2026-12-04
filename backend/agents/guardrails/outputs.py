"""
Output guardrails (Phase 3): checks on the AI's final answer before it is saved.

A plan should be plain travel text. Links, e-mail addresses, HTML or markdown in it usually mean the
model was tricked (e.g. by an instruction hidden in a guide) or slipped up. Problems go back to the model
as a fix request, like any other validation problem, so it rewrites the plan.

    find_output_problems(["Visit the museum. Book at http://x.example"])  -> "a link ('http://x.example')"
"""

import re

LINK = re.compile(r"https?://\S+|\bwww\.\S+", re.IGNORECASE)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
HTML = re.compile(r"</?[a-z][a-z0-9]*(\s[^>]*)?>", re.IGNORECASE)
MARKDOWN = re.compile(r"(^|\s)(#{1,6}\s|\*\*\S|__\S)|\[[^\]]+\]\([^)]+\)")


def find_output_problems(texts: list[str]) -> str:
    """The first problem found in the plan's text, or "" if it is clean."""
    for text in texts:
        for pattern, what in ((LINK, "a link"), (EMAIL, "an e-mail address"), (HTML, "HTML"), (MARKDOWN, "markdown")):
            match = pattern.search(text or "")
            if match:
                return (f"it contains {what} ({match.group(0).strip()[:40]!r}). Write plain travel text only: "
                        "no links, e-mail addresses, HTML or markdown")
    return ""


def plan_texts(days) -> list[str]:
    """Every free-text field of a list of DayPlan objects (titles, notes, activity names and descriptions)."""
    texts = []
    for day in days:
        texts += [day.title, day.notes]
        texts += [part for a in day.activities for part in (a.name, a.description, a.location)]
    return texts
