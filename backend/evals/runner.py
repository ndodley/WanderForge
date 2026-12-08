"""
Eval runner (Phase 3): sends each case through the SAME planner as the website (build_plan),
scores the plan with checks.py, and writes a JSON report to evals/results/.

    report = run_suite(CASES, user=demo_user, provider="openai:gpt-5.4-mini")
"""

import datetime as dt
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from agents.planner import PlannerError, build_plan
from agents.tracing import trace_config
from agents.usage.prices import cost_of

from .cases import EvalCase
from .checks import Check, plan_total, run_checks

RESULTS_DIR = Path(__file__).resolve().parent / "results"


@dataclass
class CaseResult:
    case_id: str
    checks: list[Check] = field(default_factory=list)
    seconds: float = 0.0
    models: list[str] = field(default_factory=list)
    tokens: dict = field(default_factory=dict)
    cost: float = 0.0  # estimated US dollars for this case (Phase 3, agents/usage/prices.py)
    total: float = 0.0
    error: str = ""
    plan: list[dict] = field(default_factory=list)   # what was planned, to see WHY a check failed
    tools: list[dict] = field(default_factory=list)  # tool calls in order, e.g. {"tool": "calculate_budget", ...}

    @property
    def scored(self) -> list[Check]:
        return [c for c in self.checks if c.passed is not None]

    @property
    def passed(self) -> int:
        return sum(1 for c in self.scored if c.passed)

    @property
    def fully_passed(self) -> bool:
        return not self.error and self.passed == len(self.scored)


def run_case(case: EvalCase, user=None, mode=None, provider=None, fallbacks=None, eval_run: str = "") -> CaseResult:
    """eval_run names this run of the suite in LangSmith, e.g. "2026-12-07_1530", to compare runs (Phase 3)."""
    req = case.to_request(user.id if user else None)
    trace = trace_config("create_trip", tags=["eval", case.id],
                         metadata={"eval_case": case.id, "eval_run": eval_run, "user_id": user.id if user else None})
    start = time.perf_counter()
    try:
        plan = build_plan(req, mode=mode, provider=provider, fallbacks=fallbacks, trace=trace)
    except PlannerError as exc:
        return CaseResult(case.id, seconds=round(time.perf_counter() - start, 1), error=str(exc))
    return CaseResult(
        case_id=case.id,
        checks=run_checks(plan, case),
        seconds=round(time.perf_counter() - start, 1),
        models=plan.get("models", []),
        tokens=plan.get("tokens", {}),
        cost=float(cost_of(plan.get("tokens", {}))),
        total=plan_total(plan),
        plan=plan_outline(plan),
        tools=tool_outline(plan),
    )


def plan_outline(plan: dict) -> list[dict]:
    """Each day with its activities and costs, small enough to read in the JSON report."""
    return [
        {
            "day": day["day_number"],
            "title": day["title"],
            "weather": day.get("weather", ""),
            "day_total": round(sum(float(a["estimated_cost"]) for a in day["activities"]), 2),
            "activities": [
                {"time": a["time_of_day"], "name": a["name"], "category": a["category"],
                 "cost": float(a["estimated_cost"]), "description": a.get("description", "")}
                for a in day["activities"]
            ],
        }
        for day in plan["days"]
    ]


def tool_outline(plan: dict) -> list[dict]:
    """Tool calls with their arguments and a one-line result (full results would make the report huge)."""
    outline = []
    for call in plan.get("tool_calls", []):
        result = call.get("result")
        if isinstance(result, dict) and "results" in result:
            summary = [f"{hit['guide']} p. {hit['page']}" for hit in result["results"]] or result.get("message", "")
        elif isinstance(result, dict):
            summary = result.get("message") or result.get("error") or f"{len(result.get('days', []))} days of weather"
        else:
            summary = str(result)[:120]
        outline.append({"tool": call["tool"], "args": call.get("args", {}), "result": summary})
    return outline


def summarize(results: list[CaseResult]) -> dict:
    scored = [c for r in results for c in r.scored]
    tokens_in = sum(_count(r.tokens.get("input")) for r in results)
    tokens_out = sum(_count(r.tokens.get("output")) for r in results)
    by_check: dict[str, list[bool]] = {}
    for c in scored:
        by_check.setdefault(c.name, []).append(bool(c.passed))
    return {
        "cases": len(results),
        "fully_passed": sum(r.fully_passed for r in results),
        "errors": sum(bool(r.error) for r in results),
        "checks_passed": sum(1 for c in scored if c.passed),
        "checks_total": len(scored),
        "avg_seconds": round(sum(r.seconds for r in results) / len(results), 1) if results else 0,
        "tokens": {"input": tokens_in, "output": tokens_out},
        "cost": round(sum(r.cost for r in results), 4),
        "by_check": {name: f"{sum(v)}/{len(v)}" for name, v in by_check.items()},
    }


def _count(value) -> int:
    return value if isinstance(value, int) else 0  # some models don't report usage


def save_report(results: list[CaseResult], label: str, settings: dict) -> Path:
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    safe_label = "".join(ch if ch.isalnum() or ch in "-._" else "-" for ch in label)
    path = RESULTS_DIR / f"{stamp}_{safe_label}.json"
    report = {
        "run_at": dt.datetime.now().isoformat(timespec="seconds"),
        "settings": settings,
        "summary": summarize(results),
        "cases": [{**asdict(r), "passed": r.passed, "scored": len(r.scored)} for r in results],
    }
    # ensure_ascii=False keeps "°C" and "Musée" readable instead of "\\u00b0C" and "Mus\\u00e9e"
    path.write_text(json.dumps(report, indent=2, default=str, ensure_ascii=False), encoding="utf-8")
    return path
