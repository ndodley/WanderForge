"""
Tests for the agent loop (LangGraph) with a scripted fake AI:  python manage.py test agents
The real graph, tools, validation and budget check run; only the AI's replies are pre-written,
so every path (tools, fixes, budget retries, fallback, edits) is tested for free and the same way every time.
"""

from decimal import Decimal
from unittest import mock

from django.test import TestCase
from langchain_core.messages import AIMessage, ToolMessage

from agents.graph import stream_planner_graph
from agents.llm.fallback import ModelOption
from agents.planner import PlannerError, build_plan, revise_plan
from agents.planner.tasks import CREATE_TRIP

MAIN, BACKUP = "openai · gpt-6-luna", "gemini · gemini-3.8-flash"


class ScriptedAI:
    """Stands in for a chat model: each invoke() returns the next pre-written reply (or raises it)."""

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def bind_tools(self, tools, tool_choice=None):
        return self

    def invoke(self, messages):
        self.seen.append(list(messages))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def call(name, args, n=1, tokens=(1000, 100)):
    """An AI reply that calls one tool, with made-up token counts."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"{name}-{n}", "type": "tool_call"}],
                     usage_metadata={"input_tokens": tokens[0], "output_tokens": tokens[1],
                                     "total_tokens": sum(tokens)})


def activity(name, cost, time="morning"):
    return {"time_of_day": time, "name": name, "description": "A nice visit.", "location": "Centro",
            "category": "sightseeing", "estimated_cost": cost}


def day(number, *costs):
    times = ["morning", "afternoon", "evening"]
    return {"day_number": number, "title": f"Day theme {number}", "notes": "", "weather": "",
            "activities": [activity(f"Place {number}-{i}", c, times[i % 3]) for i, c in enumerate(costs)]}


def trip_plan(*days):
    return {"title": "Lisbon in Style", "summary": "Food and views.", "days": list(days)}


REQ = {"destination": "Lisbon", "num_days": 2, "travelers": 1, "budget": Decimal("200"), "interests": "food",
       "start_date": None, "user_id": None}


def run(*models, req=REQ, trace=None):
    """build_plan in AI mode with these fake models as the main model and its backups."""
    chain = [ModelOption(label, ai) for label, ai in models]
    with mock.patch("agents.planner.ai_planner.build_chain", return_value=chain):
        return build_plan(req, mode="ai", trace=trace)


class AgentLoopTests(TestCase):
    def test_tool_then_plan(self):
        ai = ScriptedAI(
            call("calculate_budget", {"costs": [20, 30, 40, 10], "budget": 200}),
            call("TripPlan", trip_plan(day(1, 20, 30), day(2, 40, 10)), n=2),
        )
        plan = run((MAIN, ai))
        self.assertEqual(len(plan["days"]), 2)
        self.assertEqual([t["tool"] for t in plan["tool_calls"]], ["calculate_budget", "check_budget"])
        self.assertEqual(plan["models"], [MAIN])
        self.assertEqual(plan["tokens"]["by_model"][MAIN], {"input": 2000, "output": 200})
        # The tool's answer went back to the AI before its second turn
        self.assertIsInstance(ai.seen[1][-1], ToolMessage)

    def test_wrong_number_of_days_is_sent_back_to_fix(self):
        ai = ScriptedAI(
            call("TripPlan", trip_plan(day(1, 20)), n=1),               # 1 day instead of 2
            call("TripPlan", trip_plan(day(1, 20), day(2, 30)), n=2),
        )
        plan = run((MAIN, ai))
        self.assertEqual(len(plan["days"]), 2)
        self.assertIn("it has 1 days instead of 2", ai.seen[1][-1].content)

    def test_plan_with_a_link_is_sent_back(self):
        bad = trip_plan(day(1, 20), day(2, 30))
        bad["days"][0]["activities"][0]["description"] = "Book at https://tickets.example"
        ai = ScriptedAI(call("TripPlan", bad, n=1), call("TripPlan", trip_plan(day(1, 20), day(2, 30)), n=2))
        run((MAIN, ai))
        self.assertIn("a link", ai.seen[1][-1].content)

    def test_over_budget_plan_is_sent_back_once_then_accepted(self):
        ai = ScriptedAI(
            call("TripPlan", trip_plan(day(1, 150), day(2, 120)), n=1),  # $270 of $200
            call("TripPlan", trip_plan(day(1, 60), day(2, 50)), n=2),
        )
        plan = run((MAIN, ai))
        self.assertEqual(sum(a["estimated_cost"] for d in plan["days"] for a in d["activities"]), 110)
        budget_checks = [t["result"]["within_budget"] for t in plan["tool_calls"] if t["tool"] == "check_budget"]
        self.assertEqual(budget_checks, [False, True])

    def test_backup_model_takes_over_when_the_main_one_fails(self):
        main = ScriptedAI(RuntimeError("503 UNAVAILABLE"))
        backup = ScriptedAI(call("TripPlan", trip_plan(day(1, 20), day(2, 30))))
        plan = run((MAIN, main), (BACKUP, backup))
        self.assertEqual(plan["models"], [BACKUP])

    def test_every_model_failing_is_a_friendly_error(self):
        with self.assertRaisesMessage(PlannerError, "unavailable right now"):
            run((MAIN, ScriptedAI(RuntimeError("503"))), (BACKUP, ScriptedAI(RuntimeError("429"))))

    def test_plain_text_reply_gets_a_reminder(self):
        ai = ScriptedAI(AIMessage(content="Here is your plan!"), call("TripPlan", trip_plan(day(1, 20), day(2, 30))))
        run((MAIN, ai))
        self.assertEqual(len(ai.seen), 2)

    def test_unknown_tool_error_goes_back_to_the_ai(self):
        ai = ScriptedAI(call("book_hotel", {"city": "Lisbon"}), call("TripPlan", trip_plan(day(1, 20), day(2, 30))))
        run((MAIN, ai))
        self.assertIn("Unknown tool 'book_hotel'", ai.seen[1][-1].content)

    def test_gives_up_after_too_many_rounds(self):
        ai = ScriptedAI(*[call("TripPlan", trip_plan(day(1, 20)), n=i) for i in range(10)])  # always 1 day
        with self.assertRaisesMessage(PlannerError, "could not build a valid plan"):
            run((MAIN, ai))

    def test_streaming_reports_each_step(self):
        ai = ScriptedAI(call("TripPlan", trip_plan(day(1, 20), day(2, 30))))
        events = list(stream_planner_graph([ModelOption(MAIN, ai)], {**REQ, "guides": []}, CREATE_TRIP))
        texts = [e.get("text", "") for e in events]
        self.assertIn("Asking gpt-6-luna (round 1)", texts)
        self.assertTrue(any(t.startswith("Budget check passed: $50 of $200") for t in texts))
        self.assertEqual(events[-1]["type"], "result")


class EditLoopTests(TestCase):
    REQ = {**REQ, "instruction": "Make day 2 cheaper", "summary": "Food and views.", "current_days": [
        {"day_number": 1, "title": "Old town", "notes": "", "weather": "",
         "activities": [activity("Castle", 20)]},
        {"day_number": 2, "title": "Fancy day", "notes": "", "weather": "",
         "activities": [activity("Yacht lunch", 150)]},
    ]}

    def test_edit_changes_only_the_days_it_returns(self):
        ai = ScriptedAI(call("TripRevision", {"changed_days": [day(2, 15, 10)], "change_summary": "Day 2 is cheaper.",
                                              "trip_summary": "Food and views on a budget."}))
        chain = [ModelOption(MAIN, ai)]
        with mock.patch("agents.planner.ai_planner.build_chain", return_value=chain):
            revision = revise_plan(self.REQ, mode="ai")
        self.assertEqual(revision["changed_days"], [2])
        self.assertEqual(revision["change_summary"], "Day 2 is cheaper.")
        # The whole trip is budget-checked after the change: $20 kept on day 1 + $25 new on day 2
        self.assertEqual(revision["tool_calls"][-1]["result"]["total"], 45)
