"""
Tests for tracing (Phase 3):  python manage.py test agents
Nothing is sent to LangSmith: tests switch tracing off (settings.py), and LangChain's local run
collector shows what WOULD be recorded (name, tags, metadata, id).
"""

import uuid
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from langchain_core.tracers.context import collect_runs
from rest_framework.test import APIClient

from agents.admin import AIUsageAdmin
from agents.graph.tests import MAIN, REQ, ScriptedAI, call, day, run, trip_plan
from agents.guardrails import check_edit_topic
from agents.guardrails.tests import fake_classifier
from agents.models import AIUsage
from agents.planner.stub_planner import build_stub_plan
from evals.cases import CASES
from evals.runner import run_case

from . import (
    new_trace_id, trace_config, trace_url, tracing_enabled, use_system_certificates_for_tracing, with_trace,
)

TRACE_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


class TraceConfigTests(SimpleTestCase):
    def test_config_has_name_tags_metadata_and_id(self):
        config = trace_config("create_trip", tags=["plan", "", "web", "plan"],
                              metadata={"user_id": 3, "trip_id": None, "note": ""}, run_id=TRACE_ID)
        self.assertEqual(config, {"run_name": "create_trip", "tags": ["plan", "web"], "metadata": {"user_id": 3},
                                  "run_id": TRACE_ID})

    def test_with_trace_keeps_the_graph_settings(self):
        self.assertEqual(with_trace({"recursion_limit": 40}, None), {"recursion_limit": 40})
        merged = with_trace({"recursion_limit": 40}, trace_config("x", metadata={"a": 1}), b=2)
        self.assertEqual((merged["recursion_limit"], merged["metadata"]), (40, {"a": 1, "b": 2}))

    def test_trace_link_needs_the_project_address(self):
        with override_settings(TRACING_PROJECT_URL=""):  # whatever your own .env says
            self.assertEqual(trace_url(TRACE_ID), "")
        with override_settings(TRACING_PROJECT_URL="https://smith.langchain.com/o/org/projects/p/proj/"):
            self.assertEqual(trace_url(TRACE_ID),
                             f"https://smith.langchain.com/o/org/projects/p/proj/r/{TRACE_ID}?poll=true")
            self.assertEqual(trace_url(None), "")

    def test_system_certificates_only_when_tracing_is_on(self):
        with mock.patch("truststore.inject_into_ssl") as inject:
            self.assertFalse(use_system_certificates_for_tracing())  # off in tests
            inject.assert_not_called()
            with mock.patch("agents.tracing.tracing_enabled", return_value=True):
                self.assertTrue(use_system_certificates_for_tracing())
            inject.assert_called_once()

    def test_tests_never_send_traces(self):
        self.assertFalse(tracing_enabled())  # even if LANGSMITH_TRACING=true is in .env
        self.assertIsNone(new_trace_id())


class RecordedRunTests(TestCase):
    """What LangSmith would receive, captured locally."""

    def test_agent_run_is_named_tagged_and_gets_our_id(self):
        ai = ScriptedAI(call("TripPlan", trip_plan(day(1, 20), day(2, 30))))
        trace = trace_config("create_trip", tags=["plan", "web"], metadata={"usage_id": 42, "user_id": 3},
                             run_id=TRACE_ID)
        with collect_runs() as runs:
            run((MAIN, ai), trace=trace)
        root = runs.traced_runs[0]
        self.assertEqual((root.id, root.name), (TRACE_ID, "create_trip"))
        self.assertEqual(root.tags, ["plan", "web", "openai:gpt-6-luna"])  # the model is added as a tag
        metadata = root.extra["metadata"]
        self.assertEqual((metadata["usage_id"], metadata["user_id"]), (42, 3))
        self.assertEqual(metadata["model_chain"], "openai:gpt-6-luna")

    def test_eval_cases_are_tagged(self):
        with mock.patch("evals.runner.build_plan", side_effect=lambda req, **kw: build_stub_plan(req)) as plan, \
             mock.patch("agents.planner.stub_planner.time.sleep"):
            run_case(CASES[0], eval_run="2026-12-07_1530")
        trace = plan.call_args.kwargs["trace"]
        self.assertEqual(trace["tags"], ["eval", "kyoto-guide"])
        self.assertEqual(trace["metadata"], {"eval_case": "kyoto-guide", "eval_run": "2026-12-07_1530"})

    @override_settings(PLANNER_MODE="ai")
    def test_topic_check_is_traced_too(self):
        label, classifier = fake_classifier(True)
        with mock.patch("agents.guardrails.topic._classifier", return_value=(label, classifier)):
            check_edit_topic("Make day 2 cheaper", trace=trace_config("edit_topic_check", tags=["edit"]))
        self.assertEqual(classifier.config["run_name"], "edit_topic_check")


@override_settings(PLANNER_MODE="ai", AI_PLANS_PER_HOUR=0, AI_DAILY_BUDGET_USD=Decimal("0"))
@mock.patch("agents.planner.stub_planner.time.sleep")
class WebsiteTraceTests(TestCase):
    """With tracing on, each plan's usage row gets the trace id, and the trace carries the usage id."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(username="t", email="t@test.dev", password="pass12345!")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_plan_usage_row_and_trace_share_one_id(self, _):
        with mock.patch("agents.usage.tracking.new_trace_id", return_value=TRACE_ID), \
             mock.patch("agents.api.views.build_plan", side_effect=lambda req, **kw: build_stub_plan(req)) as plan:
            response = self.client.post("/api/agents/plan/", {**REQ, "destination": "Lisbon", "budget": 200,
                                                              "start_date": None}, format="json")
        self.assertEqual(response.status_code, 201)
        usage = AIUsage.objects.get()
        trace = plan.call_args.kwargs["trace"]
        self.assertEqual((usage.trace_id, trace["run_id"]), (TRACE_ID, TRACE_ID))
        self.assertEqual((trace["run_name"], trace["tags"]), ("create_trip", ["plan", "web"]))
        self.assertEqual(trace["metadata"], {"usage_id": usage.id, "user_id": self.user.id})  # ids only, no e-mail

    def test_without_tracing_there_is_no_trace_id(self, _):
        with mock.patch("agents.api.views.build_plan", side_effect=lambda req, **kw: build_stub_plan(req)):
            self.client.post("/api/agents/plan/", {**REQ, "destination": "Lisbon", "budget": 200, "start_date": None},
                             format="json")
        self.assertIsNone(AIUsage.objects.get().trace_id)

    def test_admin_shows_a_link_or_the_id(self, _):
        usage = AIUsage.objects.create(user=self.user, kind="plan", trace_id=TRACE_ID)
        admin = AIUsageAdmin(AIUsage, None)
        with override_settings(TRACING_PROJECT_URL=""):  # whatever your own .env says
            self.assertEqual(admin.trace(usage), str(TRACE_ID))
        with override_settings(TRACING_PROJECT_URL="https://smith.langchain.com/o/org/projects/p/proj"):
            self.assertIn("Open trace", admin.trace(usage))
        self.assertEqual(admin.trace(AIUsage(user=self.user, kind="plan")), "-")
