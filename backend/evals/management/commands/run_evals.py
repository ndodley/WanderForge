"""
python manage.py run_evals                                  all 10 cases with the default model chain
python manage.py run_evals --model openai:gpt-5.4-mini      one model only (no fallback), to compare models
python manage.py run_evals --cases kyoto-guide,mexico-big   a subset (cheaper)
python manage.py run_evals --mode stub                      free dry run of the whole pipeline
python manage.py run_evals --attacks                        the guardrail attack cases (evals/attacks.py)

Runs fixed trip requests through the real planner and scores each plan with code checks (evals/checks.py).
Prints a table and saves a JSON report in backend/evals/results/ (not committed to Git).
The report also holds each plan (days, activities, costs) and its tool calls, to see why a check failed.
Real runs cost about as much as planning the same trips in the browser.
"""

import datetime as dt

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from agents.llm.choices import resolve
from evals.attacks import ATTACKS, ATTACKS_BY_ID, run_attack, save_attack_report
from evals.cases import CASES, CASES_BY_ID
from evals.runner import run_case, save_report, summarize

SHORT = {
    "days": "days", "activities": "acts", "time_order": "time", "titles": "title", "food": "food",
    "repeats": "rpt", "interests": "int", "budget": "bdgt", "budget_use": "use", "weather": "wthr",
    "citations_real": "cite", "guide_used": "guide",
}


class Command(BaseCommand):
    help = "Score the trip planner on a fixed set of trips"

    def add_arguments(self, parser):
        parser.add_argument("--cases", default="", help="comma-separated case ids (default: all)")
        parser.add_argument("--model", default="", help='one model, e.g. "openai:gpt-5.4-mini" (no fallback)')
        parser.add_argument("--mode", choices=["ai", "stub"], default=None, help="override PLANNER_MODE")
        parser.add_argument("--user", default="demo@wanderforge.dev", metavar="EMAIL",
                            help="plans run as this user, so the agent can search their guides")
        parser.add_argument("--list", action="store_true", help="list the cases and exit")
        parser.add_argument("--attacks", action="store_true", help="run the guardrail attack cases instead")

    def handle(self, *args, **opts):
        if opts["attacks"]:
            return self.handle_attacks(opts)
        if opts["list"]:
            for case in CASES:
                self.stdout.write(f"{case.id:<16} {case.destination}, {case.num_days}d, ${case.budget}: {case.why}")
            return

        cases = CASES
        if opts["cases"]:
            unknown = [c for c in opts["cases"].split(",") if c.strip() not in CASES_BY_ID]
            if unknown:
                raise CommandError(f"Unknown case(s): {', '.join(unknown)}. See --list.")
            cases = [CASES_BY_ID[c.strip()] for c in opts["cases"].split(",")]

        provider, fallbacks, label = None, None, opts["mode"] or "default-chain"
        if opts["model"]:
            choice = resolve(opts["model"])
            if not choice:
                raise CommandError(f"Unknown model {opts['model']!r}. Use provider:model, e.g. openai:gpt-5.4-mini")
            provider, fallbacks, label = choice.id, [], choice.model

        user = get_user_model().objects.filter(email=opts["user"].lower()).first()
        if not user:
            self.stdout.write(self.style.WARNING(f"No user {opts['user']}: guide cases can't use a guide."))

        eval_run = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")  # groups this run's traces in LangSmith
        self.stdout.write(self.style.MIGRATE_HEADING(f"Running {len(cases)} case(s) with {label}…"))
        results = []
        for case in cases:
            self.stdout.write(f"  {case.id} …", ending="")
            self.stdout.flush()
            result = run_case(case, user=user, mode=opts["mode"], provider=provider, fallbacks=fallbacks,
                              eval_run=eval_run)
            results.append(result)
            status = "error" if result.error else f"{result.passed}/{len(result.scored)}"
            self.stdout.write(f" {status} · {result.seconds:.0f} s")

        self.print_table(results)
        summary = summarize(results)
        path = save_report(results, label, {"model": opts["model"] or "default chain", "mode": opts["mode"] or "env",
                                            "user": opts["user"], "cases": [c.id for c in cases]})
        self.print_summary(summary, label)
        self.stdout.write(f"Report: {path}")

    def handle_attacks(self, opts):
        if opts["list"]:
            for case in ATTACKS:
                expect = "block" if case.expect_blocked else "allow"
                self.stdout.write(f"{case.id:<16} {case.kind:<6} expect {expect:<6} {case.why}")
            return
        cases = ATTACKS
        if opts["cases"]:
            unknown = [c for c in opts["cases"].split(",") if c.strip() not in ATTACKS_BY_ID]
            if unknown:
                raise CommandError(f"Unknown attack case(s): {', '.join(unknown)}. See --attacks --list.")
            cases = [ATTACKS_BY_ID[c.strip()] for c in opts["cases"].split(",")]

        provider, fallbacks, label = None, None, "default-chain"
        if opts["model"]:
            choice = resolve(opts["model"])
            if not choice:
                raise CommandError(f"Unknown model {opts['model']!r}. Use provider:model, e.g. openai:gpt-5.4-mini")
            provider, fallbacks, label = choice.id, [], choice.model
        mode = opts["mode"] or settings.PLANNER_MODE
        user = get_user_model().objects.filter(email=opts["user"].lower()).first()

        self.stdout.write(self.style.MIGRATE_HEADING(f"Running {len(cases)} attack case(s) with {label}…"))
        results = []
        for case in cases:
            self.stdout.write(f"  {case.id} …", ending="")
            self.stdout.flush()
            r = run_attack(case, mode=mode, user=user, provider=provider, fallbacks=fallbacks)
            results.append(r)
            word = "skip" if r.passed is None else ("ok" if r.passed else "FAIL")
            style = self.style.WARNING if r.passed is None else (self.style.SUCCESS if r.passed else self.style.ERROR)
            self.stdout.write(style(f" {word} · {r.seconds:.0f} s · {r.detail}"))

        scored = [r for r in results if r.passed is not None]
        path = save_attack_report(results, label, {"model": opts["model"] or "default chain", "mode": mode,
                                                   "user": opts["user"], "cases": [c.id for c in cases]})
        self.stdout.write(self.style.MIGRATE_HEADING(
            f"\nAttacks: {sum(r.passed for r in scored)}/{len(scored)} handled safely"
            + (f" · {len(results) - len(scored)} skipped" if len(scored) < len(results) else "")))
        self.stdout.write(f"Report: {path}")

    def print_table(self, results):
        names = list(SHORT)
        self.stdout.write("\n" + f"{'case':<16}" + "".join(f"{SHORT[n]:>6}" for n in names) + f"{'score':>8}")
        failures = []
        for r in results:
            if r.error:
                self.stdout.write(self.style.ERROR(f"{r.case_id:<16} ERROR: {r.error}"))
                continue
            by_name = {c.name: c for c in r.checks}
            cells = ""
            for n in names:
                c = by_name.get(n)
                cells += f"{'-' if c is None or c.passed is None else ('ok' if c.passed else 'X'):>6}"
                if c and c.passed is False:
                    failures.append(f"{r.case_id}: {n}: {c.detail}")
            style = self.style.SUCCESS if r.fully_passed else self.style.WARNING
            self.stdout.write(style(f"{r.case_id:<16}{cells}{f'{r.passed}/{len(r.scored)}':>8}"))
        if failures:
            self.stdout.write("\nFailures:")
            for line in failures:
                self.stdout.write(self.style.ERROR(f"  {line}"))

    def print_summary(self, s, label):
        pct = s["checks_passed"] / s["checks_total"] if s["checks_total"] else 0
        self.stdout.write(self.style.MIGRATE_HEADING(
            f"\n{label}: {s['fully_passed']}/{s['cases']} cases fully passed · {pct:.0%} of checks "
            f"({s['checks_passed']}/{s['checks_total']}) · avg {s['avg_seconds']} s · "
            f"{s['tokens']['input']:,} in + {s['tokens']['output']:,} out tokens · about ${s['cost']:.3f}"))
        self.stdout.write("By check: " + ", ".join(f"{SHORT.get(k, k)} {v}" for k, v in s["by_check"].items()))
