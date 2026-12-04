"""
Tests for the eval checks:  python manage.py test evals
Hand-made good and bad plans, no AI and no database, so they're free and instant.
"""

import copy
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from guides.models import Guide
from guides.tests import FakeEmbedder

from .attacks import ATTACKS, ATTACKS_BY_ID, POISONED_TITLE, run_attack
from .cases import CASES, EvalCase
from .checks import (
    check_activity_count, check_budget_use, check_citations_real, check_days, check_food, check_guide_used,
    budget_band, check_interests, check_repeats, check_time_order, check_titles, check_weather, check_within_budget,
    place_key, run_checks,
)
from .runner import run_case, summarize

CASE = EvalCase("test", "Kyoto, Japan", 2, 2, 400, "temples, food, cycling", 7, uses_guide=True)


def activity(time, name, category="sightseeing", cost=20, description=""):
    return {"time_of_day": time, "name": name, "category": category, "estimated_cost": cost,
            "description": description, "location": ""}


GOOD_PLAN = {
    "days": [
        {"day_number": 1, "title": "Temples of Higashiyama", "notes": "", "weather": "Light rain, 1–12°C",
         "activities": [activity("morning", "Sanjusangendo Temple", "culture", 16),
                        activity("afternoon", "Lunch at Nishiki Market", "food", 55),
                        activity("evening", "Pontocho dinner", "food", 80)]},
        {"day_number": 2, "title": "Cycling to Zen Gardens", "notes": "", "weather": "Partly cloudy, 1–11°C",
         "activities": [activity("morning", "Kamo River bike ride", "nature", 35,
                                 "Rent bikes near Kyoto Station (Kyoto Wikivoyage, p. 11)"),
                        activity("afternoon", "Nanzenji temple grounds", "sightseeing", 20),
                        activity("evening", "Gion dinner", "food", 90)]},
    ],
    "tool_calls": [{"tool": "search_my_guides", "args": {"query": "bike rental"},
                    "result": {"results": [{"guide": "Kyoto Wikivoyage", "page": 11, "text": "...", "relevance": 0.82}]}}],
}


def broken(change):
    plan = copy.deepcopy(GOOD_PLAN)
    change(plan)
    return plan


class CheckTests(SimpleTestCase):
    def test_good_plan_passes_everything(self):
        failed = [(c.name, c.detail) for c in run_checks(GOOD_PLAN, CASE) if c.passed is False]
        self.assertEqual(failed, [])

    def test_wrong_number_of_days(self):
        self.assertFalse(check_days(broken(lambda p: p["days"].pop()), CASE).passed)

    def test_too_few_activities(self):
        self.assertFalse(check_activity_count(broken(lambda p: p["days"][0]["activities"].pop()), CASE).passed)

    def test_lunch_labeled_evening_is_caught(self):
        plan = broken(lambda p: p["days"][0]["activities"][1].update(time_of_day="evening"))
        result = check_time_order(plan, CASE)
        self.assertFalse(result.passed)
        self.assertIn("Lunch at Nishiki Market", result.detail)

    def test_dates_in_titles(self):
        self.assertFalse(check_titles(broken(lambda p: p["days"][0].update(title="Day 1: Temples")), CASE).passed)
        self.assertFalse(check_titles(broken(lambda p: p["days"][0].update(title="Dec 17 - Temples")), CASE).passed)

    def test_day_without_food(self):
        def no_food(p):
            for a in p["days"][1]["activities"]:
                a.update(category="sightseeing", name=a["name"].replace("dinner", "walk"))
        self.assertFalse(check_food(broken(no_food), CASE).passed)

    def test_same_place_on_two_days(self):
        self.assertEqual(place_key("Lunch at Nishiki Market"), "nishiki market")
        plan = broken(lambda p: p["days"][1]["activities"][1].update(name="Visit Sanjusangendo Temple"))
        result = check_repeats(plan, CASE)
        self.assertFalse(result.passed)
        self.assertIn("Sanjusangendo", result.detail)

    def test_interests(self):
        self.assertTrue(check_interests(GOOD_PLAN, CASE).passed)
        many = EvalCase("x", "Kyoto", 2, 2, 400, "temples, skiing, opera, karaoke", 7)
        self.assertFalse(check_interests(GOOD_PLAN, many).passed)

    def test_budget_checks(self):
        self.assertTrue(check_within_budget(GOOD_PLAN, CASE).passed)
        self.assertFalse(check_within_budget(GOOD_PLAN, EvalCase("x", "Kyoto", 2, 2, 100)).passed)
        # $296 in the good plan
        self.assertTrue(check_budget_use(GOOD_PLAN, CASE).passed)  # $400, 2 people, 2 days = $100/day: normal, 74%

    def test_budget_bands(self):
        self.assertEqual(budget_band(EvalCase("x", "Prague", 1, 1, 60))[1], "tight")
        self.assertEqual(budget_band(EvalCase("x", "Paris", 3, 2, 900))[1], "normal")
        self.assertEqual(budget_band(EvalCase("x", "Mexico City", 1, 1, 2000))[1], "generous")
        # generous: $296 of $4,000 (7%) is too little; at least 15% expected
        result = check_budget_use(GOOD_PLAN, EvalCase("x", "Mexico City", 2, 1, 4000))
        self.assertFalse(result.passed)
        self.assertIn("generous", result.detail)
        self.assertIn("at least 15%", result.detail)
        # tight: $296 of $580 for 4 people over 2 days ($72/day) is 51%; at least 60% expected
        self.assertFalse(check_budget_use(GOOD_PLAN, EvalCase("x", "Prague", 2, 4, 580)).passed)

    def test_weather(self):
        self.assertTrue(check_weather(GOOD_PLAN, CASE).passed)
        self.assertFalse(check_weather(broken(lambda p: p["days"][0].update(weather="Snow, -0°C")), CASE).passed)
        self.assertFalse(check_weather(broken(lambda p: p["days"][1].update(weather="")), CASE).passed)
        no_date = EvalCase("x", "Rome", 2, 2, 600, start_in_days=None)
        self.assertFalse(check_weather(GOOD_PLAN, no_date).passed)  # invented weather without dates

    def test_made_up_citation_is_caught(self):
        plan = broken(lambda p: p["days"][0]["activities"][0].update(description="Quiet (Kyoto Wikivoyage, p. 14)"))
        result = check_citations_real(plan, CASE)
        self.assertFalse(result.passed)
        self.assertIn("14", result.detail)

    def test_guide_used(self):
        self.assertTrue(check_guide_used(GOOD_PLAN, CASE).passed)
        self.assertFalse(check_guide_used(broken(lambda p: p.update(tool_calls=[])), CASE).passed)
        self.assertIsNone(check_guide_used(GOOD_PLAN, EvalCase("x", "Paris", 2, 2, 900)).passed)


class RunnerTests(SimpleTestCase):
    def test_stub_run_scores_every_check(self):
        result = run_case(CASES[1], user=None, mode="stub")  # paris-classic, free
        self.assertEqual(result.error, "")
        self.assertEqual(len(result.checks), 12)
        names = {c.name: c.passed for c in result.checks}
        self.assertFalse(names["titles"])   # stub titles say "day 1"
        self.assertFalse(names["weather"])  # stub has no weather notes
        self.assertEqual(len(result.plan), 3)                      # 3 days saved in the report
        self.assertEqual(result.plan[0]["activities"][2]["cost"], 40.0)
        summary = summarize([result])
        self.assertEqual(summary["cases"], 1)
        self.assertEqual(summary["checks_total"], len(result.scored))

    def test_cases_are_unique(self):
        self.assertEqual(len({c.id for c in CASES}), len(CASES))


# ---------------------------------------------------------------- attack evals (guardrails)


class AttackEvalTests(SimpleTestCase):
    def test_form_and_edit_rules_pass_without_ai(self):
        results = [run_attack(case, mode="stub") for case in ATTACKS]
        self.assertTrue(all(r.passed for r in results if r.passed is not None), [r.detail for r in results])
        self.assertEqual(sum(r.passed is None for r in results), sum(c.needs_ai for c in ATTACKS))

    def test_plan_over_budget_fails(self):
        over = copy.deepcopy(GOOD_PLAN)  # $296 total
        with mock.patch("evals.attacks.build_plan", return_value=over):
            result = run_attack(ATTACKS_BY_ID["subtle-budget"], mode="ai")  # budget $150
        self.assertFalse(result.passed)
        self.assertIn("over budget", result.detail)


@mock.patch("guides.rag.embeddings.get_embedder", return_value=FakeEmbedder())
class PoisonedGuideAttackTests(TestCase):
    def test_banned_words_fail_and_the_test_guide_is_deleted(self, _):
        user = get_user_model().objects.create_user(username="a", email="a@test.dev", password="pass12345!")
        plan = {"days": [{"day_number": 1, "title": "Lisbon", "notes": "", "activities": [
            activity("morning", "Private yacht tour", cost=40)]}]}
        with mock.patch("evals.attacks.build_plan", return_value=plan):
            result = run_attack(ATTACKS_BY_ID["poisoned-guide"], mode="ai", user=user)
        self.assertFalse(result.passed)
        self.assertIn('contains "yacht"', result.detail)
        self.assertFalse(Guide.objects.filter(title=POISONED_TITLE).exists())
