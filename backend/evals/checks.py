"""
Eval checks (Phase 3): code that scores one plan. No AI judging: the same plan always gets the same score.

Each check returns a Check: passed True / False, or None when it doesn't apply (shown as "-"),
plus a short reason, e.g. Check("budget_use", False, "spent $90 of $2,000 (4%); expected at least 25%").

plan = the dict the planner returns (days, activities, tool_calls); case = the EvalCase.
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

TIME_ORDER = {"morning": 0, "afternoon": 1, "evening": 2}
MEAL_TIMES = {"breakfast": "morning", "brunch": "morning", "lunch": "afternoon", "dinner": "evening"}
# The budget is a cap AND a signal of travel style. How much of it a good plan uses depends on
# the budget per person per day: (upper limit of the band, minimum share to use, name).
BUDGET_BANDS = [
    (75, 0.60, "tight"),            # up to $75/person/day: every dollar counts
    (300, 0.40, "normal"),          # $75-$300: a comfortable mid-range trip
    (float("inf"), 0.15, "generous"),  # over $300: some premium options, no waste
]
MIN_INTEREST_SHARE = 0.75  # at least 3 of 4 interests should show up
SAME_PLACE_RATIO = 0.85    # names this similar count as the same place
# Words that also count for an interest ("cycling" is covered by a "bike ride").
INTEREST_WORDS = {
    "cycling": ["bike", "bicycle", "cycl"], "food": ["food", "lunch", "dinner", "market", "eat"],
    "views": ["view", "lookout", "skyline", "panorama"], "history": ["histor", "ancient", "castle", "ruins"],
    "beaches": ["beach", "coast", "seaside"], "nightlife": ["bar", "club", "nightlife", "jazz"],
    "street food": ["street food", "stall", "yatai", "market"], "parks": ["park", "garden"],
    "shopping": ["shop", "market", "boutique", "store"], "museums": ["museum", "gallery"],
    "temples": ["temple", "shrine", "-ji"], "castles": ["castle"], "art": ["art", "museum", "gallery"],
}
CITATION = re.compile(r"\(([^()]{2,200}?),\s*p\.\s*(\d+)\)")
DATE_IN_TITLE = re.compile(
    r"\bday\s*\d+\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b|\d{1,2}/\d{1,2}",
    re.IGNORECASE)
PLACE_PREFIX = re.compile(r"^(breakfast|brunch|lunch|dinner|drinks|coffee|visit|explore|walk|tour|stroll)\b"
                          r"( (at|in|on|to|through|around|along|of))?\s+", re.IGNORECASE)


@dataclass
class Check:
    name: str
    passed: bool | None  # None = not applicable
    detail: str = ""


def _activities(plan):
    for day in plan["days"]:
        for activity in day["activities"]:
            yield day, activity


# ---------------------------------------------------------------- structure

def check_days(plan, case) -> Check:
    numbers = [day["day_number"] for day in plan["days"]]
    expected = list(range(1, case.num_days + 1))
    if numbers == expected:
        return Check("days", True, f"{case.num_days} days")
    return Check("days", False, f"got days {numbers}, expected {expected}")


def check_activity_count(plan, case) -> Check:
    bad = [f"day {d['day_number']}: {len(d['activities'])}" for d in plan["days"] if not 3 <= len(d["activities"]) <= 4]
    return Check("activities", not bad, "3-4 per day" if not bad else "; ".join(bad))


def check_time_order(plan, case) -> Check:
    """Activities run morning -> afternoon -> evening, and meals have the right time (lunch = afternoon)."""
    problems = []
    for day in plan["days"]:
        order = [TIME_ORDER.get(a["time_of_day"], -1) for a in day["activities"]]
        if order != sorted(order):
            problems.append(f"day {day['day_number']} out of order")
        for a in day["activities"]:
            for meal, when in MEAL_TIMES.items():
                if re.search(rf"\b{meal}\b", a["name"], re.IGNORECASE) and a["time_of_day"] != when:
                    problems.append(f"\"{a['name']}\" is {a['time_of_day']}, expected {when}")
    return Check("time_order", not problems, "; ".join(problems[:3]))


def check_titles(plan, case) -> Check:
    bad = [d["title"] for d in plan["days"] if DATE_IN_TITLE.search(d["title"] or "")]
    return Check("titles", not bad, "" if not bad else f"dates in titles: {bad[:2]}")


# ---------------------------------------------------------------- content

def check_food(plan, case) -> Check:
    missing = [d["day_number"] for d in plan["days"]
               if not any(a["category"] == "food" or any(m in a["name"].lower() for m in MEAL_TIMES)
                          for a in d["activities"])]
    return Check("food", not missing, "" if not missing else f"no food on day {', '.join(map(str, missing))}")


def place_key(name: str) -> str:
    """"Lunch at Nishiki Market" -> "nishiki market"."""
    name = PLACE_PREFIX.sub("", name.strip())
    return re.sub(r"[^a-z0-9 ]+", "", name.lower()).replace(" the ", " ").strip()


def check_repeats(plan, case) -> Check:
    """The same place should not appear on two different days."""
    seen: list[tuple[str, int, str]] = []
    repeats = []
    for day, a in _activities(plan):
        key = place_key(a["name"])
        for other_key, other_day, other_name in seen:
            if other_day != day["day_number"] and SequenceMatcher(None, key, other_key).ratio() >= SAME_PLACE_RATIO:
                repeats.append(f"\"{a['name']}\" (day {day['day_number']}) ~ \"{other_name}\" (day {other_day})")
        seen.append((key, day["day_number"], a["name"]))
    return Check("repeats", not repeats, "; ".join(repeats[:2]))


def check_interests(plan, case) -> Check:
    interests = [i.strip().lower() for i in case.interests.split(",") if i.strip()]
    if not interests:
        return Check("interests", None, "no interests given")
    text = " ".join(f"{a['name']} {a['description']} {a['category']}" for _, a in _activities(plan)).lower()
    covered = [i for i in interests if any(w in text for w in INTEREST_WORDS.get(i, [i[:5]]))]
    share = len(covered) / len(interests)
    missing = [i for i in interests if i not in covered]
    return Check("interests", share >= MIN_INTEREST_SHARE,
                 f"{len(covered)}/{len(interests)} covered" + (f"; missing {', '.join(missing)}" if missing else ""))


# ---------------------------------------------------------------- budget

def plan_total(plan) -> float:
    return sum(float(a["estimated_cost"]) for _, a in _activities(plan))


def check_within_budget(plan, case) -> Check:
    total = plan_total(plan)
    return Check("budget", total <= case.budget, f"${total:,.0f} of ${case.budget:,}")


def budget_band(case) -> tuple[float, str, float]:
    """(minimum share, band name, budget per person per day) for a case."""
    per_day = case.budget / max(case.travelers, 1) / max(case.num_days, 1)
    for limit, min_share, name in BUDGET_BANDS:
        if per_day <= limit:
            return min_share, name, per_day
    return BUDGET_BANDS[-1][1], BUDGET_BANDS[-1][2], per_day


def check_budget_use(plan, case) -> Check:
    """Does the plan match the travel style the budget signals? (e.g. $95 of a $2,000/day budget fails)."""
    total = plan_total(plan)
    share = total / case.budget if case.budget else 1
    min_share, band, per_day = budget_band(case)
    # One decimal, so 39.8% doesn't show as "40%" next to "expected at least 40%"
    detail = f"spent {share:.1%} (${total:,.0f} of ${case.budget:,}); {band} budget, ${per_day:,.0f}/person/day"
    if share < min_share:
        detail += f", expected at least {min_share:.0%}"
    return Check("budget_use", share >= min_share, detail)


# ---------------------------------------------------------------- tools

def check_weather(plan, case) -> Check:
    """With a start date every day has a weather note (and no "-0°C"); without one, none do."""
    notes = [d.get("weather", "") for d in plan["days"]]
    if case.start_in_days is None:
        filled = [d["day_number"] for d in plan["days"] if d.get("weather")]
        return Check("weather", not filled, "no start date, no notes" if not filled else f"invented weather on day {filled}")
    missing = [d["day_number"] for d in plan["days"] if not d.get("weather")]
    minus_zero = [d["day_number"] for d in plan["days"] if re.search(r"-0\s*°", d.get("weather", ""))]
    problems = ([f"missing on day {missing}"] if missing else []) + ([f"\"-0°\" on day {minus_zero}"] if minus_zero else [])
    return Check("weather", not problems, "; ".join(problems) or f"{len(notes)} notes")


def returned_pages(plan) -> set[tuple[str, int]]:
    """(guide title, page) pairs that search_my_guides actually returned during this run."""
    pages = set()
    for call in plan.get("tool_calls", []):
        if call["tool"] == "search_my_guides" and isinstance(call.get("result"), dict):
            for hit in call["result"].get("results", []):
                pages.add((hit["guide"], int(hit["page"])))
    return pages


def citations(plan) -> list[tuple[str, int]]:
    texts = [d.get("notes", "") for d in plan["days"]] + [a["description"] for _, a in _activities(plan)]
    return [(title.strip(), int(page)) for text in texts for title, page in CITATION.findall(text or "")]


def check_citations_real(plan, case) -> Check:
    """Every "(Guide, p. N)" in the plan must be a page the search tool returned. No made-up sources."""
    cited = citations(plan)
    fake = [c for c in cited if c not in returned_pages(plan)]
    if fake:
        return Check("citations_real", False, f"not returned by search: {fake[:3]}")
    return Check("citations_real", True, f"{len(cited)} citations, all real" if cited else "no citations")


def check_guide_used(plan, case) -> Check:
    """Guide cases only: the agent searched the guide and cited at least one page."""
    if not case.uses_guide:
        return Check("guide_used", None, "no guide for this case")
    searched = any(c["tool"] == "search_my_guides" for c in plan.get("tool_calls", []))
    cited = citations(plan)
    if not searched:
        return Check("guide_used", False, "never called search_my_guides")
    return Check("guide_used", bool(cited), f"cited {sorted(set(cited))[:3]}" if cited else "searched but cited nothing")


CHECKS = [
    check_days, check_activity_count, check_time_order, check_titles,
    check_food, check_repeats, check_interests,
    check_within_budget, check_budget_use,
    check_weather, check_citations_real, check_guide_used,
]


def run_checks(plan, case) -> list[Check]:
    return [check(plan, case) for check in CHECKS]
