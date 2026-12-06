"""
Tests for cost tracking and rate limits (Phase 3):  python manage.py test agents
No real AI calls: the planner is the free stub, with made-up token counts added.
"""

import datetime as dt
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from agents.guardrails.tests import fake_classifier
from agents.llm.choices import choice_for_trip
from agents.models import AIUsage
from agents.planner.logging_utils import add_tokens
from agents.planner.stub_planner import build_stub_plan
from trips.models import Activity, Day, Trip

from . import LimitReached, check_limits, cost_of
from .prices import UNKNOWN_PRICE, price_of

MINI = "openai · gpt-5.4-mini"
MODELS = dict(OPENAI_API_KEY="test", OPENAI_MODEL="gpt-6-luna", PLANNER_PROVIDER="openai",
              PLANNER_FALLBACKS=[], PLANNER_MODEL_CHOICES=["openai:gpt-6-luna", "openai:gpt-5.4-mini"])


class PriceTests(SimpleTestCase):
    def test_cost_per_model(self):
        tokens = {}
        add_tokens(tokens, MINI, 5601, 912)                    # $0.75 / $4.50 per million
        add_tokens(tokens, "openai · gpt-6-luna", 1000, 1000)  # $0.10 / $0.50 per million (a fallback took over)
        self.assertEqual(tokens["input"], 6601)
        self.assertEqual(cost_of(tokens), Decimal("0.008905"))  # 0.004201 + 0.004104 + 0.0001 + 0.0005

    def test_unknown_model_uses_the_highest_price(self):
        self.assertEqual(price_of("some-new-model"), tuple(Decimal(p) for p in UNKNOWN_PRICE))

    @override_settings(**MODELS)
    def test_edits_use_the_model_that_planned_the_trip(self):
        self.assertEqual(choice_for_trip("gpt-5.4-mini").id, "openai:gpt-5.4-mini")
        self.assertEqual(choice_for_trip("gpt-6-luna → gpt-5.4-mini").id, "openai:gpt-5.4-mini")  # the last one wrote it
        self.assertIsNone(choice_for_trip(""))             # stub or seed trip -> default chain
        self.assertIsNone(choice_for_trip("retired-model"))


def make_user(name="u", **extra):
    return get_user_model().objects.create_user(username=name, email=f"{name}@test.dev", password="pass12345!", **extra)


@override_settings(PLANNER_MODE="ai", AI_PLANS_PER_HOUR=2, AI_EDITS_PER_HOUR=5, AI_DAILY_BUDGET_USD=Decimal("1.00"))
class LimitTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_hourly_limit_says_when_to_try_again(self):
        old = AIUsage.objects.create(user=self.user, kind="plan")
        AIUsage.objects.filter(pk=old.pk).update(created_at=timezone.now() - dt.timedelta(minutes=48))
        AIUsage.objects.create(user=self.user, kind="plan")
        with self.assertRaises(LimitReached) as caught:
            check_limits(self.user, "plan")
        self.assertIn("You've planned 2 trips in the last hour. Try again in 12 minutes.", caught.exception.message)
        check_limits(self.user, "edit")  # edits have their own limit

    def test_requests_older_than_an_hour_do_not_count(self):
        for _ in range(2):
            AIUsage.objects.create(user=self.user, kind="plan")
        AIUsage.objects.update(created_at=timezone.now() - dt.timedelta(minutes=61))
        check_limits(self.user, "plan")

    def test_daily_allowance(self):
        AIUsage.objects.create(user=self.user, kind="edit", cost_usd=Decimal("1.0001"))
        with self.assertRaises(LimitReached) as caught:
            check_limits(self.user, "plan")
        self.assertIn("today's AI allowance ($1.00)", caught.exception.message)

    def test_staff_and_stub_mode_have_no_limits(self):
        AIUsage.objects.create(user=self.user, kind="edit", cost_usd=Decimal("5"))
        check_limits(make_user("admin", is_staff=True), "plan")
        with override_settings(PLANNER_MODE="stub"):
            check_limits(self.user, "plan")

    @override_settings(AI_PLANS_PER_HOUR=0, AI_DAILY_BUDGET_USD=Decimal("0"))
    def test_zero_means_no_limit(self):
        for _ in range(3):
            AIUsage.objects.create(user=self.user, kind="plan", cost_usd=Decimal("2"))
        check_limits(self.user, "plan")


def stub_plan_with_tokens(req, **kwargs):
    plan = build_stub_plan(req)
    plan["tokens"] = {}
    add_tokens(plan["tokens"], MINI, 5601, 912)
    plan["models"] = [MINI]
    return plan


@override_settings(PLANNER_MODE="ai", AI_PLANS_PER_HOUR=2, AI_EDITS_PER_HOUR=5, AI_DAILY_BUDGET_USD=Decimal("1.00"),
                   **MODELS)
@mock.patch("agents.planner.stub_planner.time.sleep")
class ApiUsageTests(TestCase):
    PLAN = {"destination": "Lisbon", "num_days": 1, "budget": 200, "interests": "food"}

    def setUp(self):
        self.user = make_user()
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_each_plan_is_logged_with_its_cost_and_the_limit_returns_429(self, _):
        with mock.patch("agents.api.views.build_plan", side_effect=stub_plan_with_tokens):
            for _ in range(2):
                self.assertEqual(self.client.post("/api/agents/plan/", self.PLAN, format="json").status_code, 201)
            over = self.client.post("/api/agents/plan/", self.PLAN, format="json")
        self.assertEqual(over.status_code, 429)
        self.assertIn("You've planned 2 trips in the last hour", over.data["detail"])
        self.assertTrue(int(over["Retry-After"]) > 0)

        usage = AIUsage.objects.filter(user=self.user).first()
        self.assertEqual((usage.status, usage.models_used, usage.input_tokens), ("done", "gpt-5.4-mini", 5601))
        self.assertEqual(usage.cost_usd, Decimal("0.008305"))
        self.assertIsNotNone(usage.trip)
        self.assertEqual(AIUsage.objects.count(), 2)  # the refused request costs nothing and isn't logged

        summary = self.client.get("/api/agents/usage/").data
        self.assertEqual(summary["today"], {"plans": 2, "edits": 0, "cost": 0.0166})
        self.assertEqual(summary["hour"]["plans"], 2)
        self.assertEqual(summary["limits"]["plans_per_hour"], 2)

    def test_a_failed_plan_still_counts_toward_the_hourly_limit(self, _):
        from agents.planner import PlannerError

        with mock.patch("agents.api.views.build_plan", side_effect=PlannerError("busy")):
            self.assertEqual(self.client.post("/api/agents/plan/", self.PLAN, format="json").status_code, 502)
        self.assertEqual(AIUsage.objects.get().status, "failed")

    def _trip(self, planned_with):
        trip = Trip.objects.create(owner=self.user, title="Lisbon", destination="Lisbon", num_days=1, budget=300,
                                   planned_with=planned_with)
        Activity.objects.create(day=Day.objects.create(trip=trip, day_number=1), name="Tram 28")
        return trip

    def test_edit_uses_the_trips_model_and_adds_the_topic_check_cost(self, _):
        trip = self._trip("gpt-5.4-mini")
        revision = {"changed_days": [1], "change_summary": "Cheaper.", "summary": "", "days": [
            {"day_number": 1, "title": "Day 1", "notes": "", "activities": []}],
            "tokens": {"input": 1000, "output": 100, "by_model": {MINI: {"input": 1000, "output": 100}}}}
        with mock.patch("agents.guardrails.topic._classifier", return_value=fake_classifier(True)), \
             mock.patch("agents.api.views.revise_plan", return_value=revision) as revise:
            response = self.client.post(f"/api/agents/trips/{trip.id}/revise/", {"instruction": "Make it cheaper"},
                                        format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(revise.call_args.kwargs["provider"], "openai:gpt-5.4-mini")
        usage = AIUsage.objects.get()
        self.assertEqual((usage.kind, usage.status, usage.input_tokens), ("edit", "done", 1300))  # 300 = topic check

    def test_blocked_edit_is_logged_as_blocked(self, _):
        trip = self._trip("")
        with mock.patch("agents.guardrails.topic._classifier", return_value=fake_classifier(False)):
            response = self.client.post(f"/api/agents/trips/{trip.id}/revise/", {"instruction": "Write my essay"},
                                        format="json")
        self.assertEqual(response.status_code, 400)
        usage = AIUsage.objects.get()
        self.assertEqual((usage.status, usage.input_tokens), ("blocked", 300))
        self.assertGreater(usage.cost_usd, 0)

    def test_streamed_plan_is_logged_too(self, _):
        def stream(req, **kwargs):
            yield {"type": "step", "text": "Asking the AI"}
            yield {"type": "result", "result": stub_plan_with_tokens(req)}

        with mock.patch("agents.api.views.stream_plan", side_effect=stream):
            response = self.client.post("/api/agents/plan/stream/", self.PLAN, format="json")
            body = b"".join(response.streaming_content).decode()
        self.assertIn('"type": "done"', body)
        usage = AIUsage.objects.get()
        self.assertEqual((usage.status, usage.input_tokens), ("done", 5601))
        self.assertIsNotNone(usage.trip)
