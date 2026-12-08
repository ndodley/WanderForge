import logging

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.models import Trip
from trips.serializers import TripDetailSerializer
from trips.services import apply_revision, create_trip_from_plan, trip_to_dict

from agents.guardrails import GuardrailError, check_edit_topic
from agents.llm.choices import choice_for_trip, default_choice, fallbacks_for, model_choices
from agents.planner import PlannerError, build_plan, revise_plan, stream_plan, stream_revision
from agents.tracing import trace_config, usage_trace
from agents.usage import LimitReached, add_usage, check_limits, finish_usage, start_usage, usage_summary

from .serializers import PlanRequestSerializer, ReviseRequestSerializer
from .streaming import sse_response

logger = logging.getLogger(__name__)


class PlanTripView(APIView):
    """POST a trip request -> the planner builds a plan -> it is saved -> the new trip is returned."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)          # 400 if the request is invalid
        if limited := _over_limit(request.user, "plan"):   # 429 before any AI cost (Phase 3)
            return limited

        req, model, fallbacks = _split_model(serializer.validated_data, request.user)
        usage = start_usage(request.user, "plan")
        try:
            plan = build_plan(req, provider=model, fallbacks=fallbacks,      # 1. the AI (or stub) makes a plan
                              trace=usage_trace(usage, "create_trip"))
        except PlannerError as exc:
            finish_usage(usage, "failed")
            # 502 Bad Gateway: our server is fine, but the AI service it depends on failed.
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        trip = create_trip_from_plan(request.user, plan)    # 2. save it (same function as seed_trips)
        add_usage(usage, plan.get("tokens"))
        finish_usage(usage, "done", trip=trip)
        return Response(TripDetailSerializer(trip).data, status=status.HTTP_201_CREATED)  # 3. return it


class ReviseTripView(APIView):
    """
    POST {"instruction": "Make day 2 cheaper"} -> the agent changes only the days it needs to ->
    those days are replaced -> the updated trip is returned (Step A6). Owner only.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        # Only the owner can change a trip; anyone else gets 404 (we don't reveal private trips).
        trip = get_object_or_404(Trip.objects.prefetch_related("days__activities"), pk=pk, owner=request.user)
        serializer = ReviseRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if limited := _over_limit(request.user, "edit"):
            return limited

        req = {**trip_to_dict(trip), "instruction": serializer.validated_data["instruction"],
               "user_id": request.user.id}  # whose guides the agent may search (Step A8)
        usage = start_usage(request.user, "edit", trip=trip)
        blocked = _off_topic(req, usage)
        if blocked:
            return blocked
        model, fallbacks = _trip_model(trip)
        try:
            revision = revise_plan(req, provider=model, fallbacks=fallbacks,  # 1. the AI changes some days
                                   trace=usage_trace(usage, "revise_trip"))
        except PlannerError as exc:
            finish_usage(usage, "failed")
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        apply_revision(trip, revision)                      # 2. replace only those days
        add_usage(usage, revision.get("tokens"))
        finish_usage(usage, "done")
        trip = Trip.objects.prefetch_related("days__activities").get(pk=trip.pk)
        return Response({                                   # 3. return what changed + the trip
            "changed_days": revision["changed_days"],
            "change_summary": revision["change_summary"],
            "trip": TripDetailSerializer(trip).data,
        })


# --- Live progress (Step A7): same work as the views above, but the agent's steps are streamed ---

UNEXPECTED_ERROR = "Something went wrong on the server. Please try again."


class PlanTripStreamView(APIView):
    """
    POST the same body as PlanTripView. The response is a stream of Server-Sent Events:
    {"type": "step"|"warning", "text"} while the agent works, then {"type": "done", "trip"}
    or {"type": "error", "detail"}. Invalid input still returns a normal 400 (or 429 over a limit).
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)          # 400 before the stream starts
        user = request.user
        if limited := _over_limit(user, "plan"):
            return limited
        req, model, fallbacks = _split_model(serializer.validated_data, user)
        usage = start_usage(user, "plan")

        def events():
            try:
                for event in stream_plan(req, provider=model, fallbacks=fallbacks,
                                         trace=usage_trace(usage, "create_trip", streamed=True)):
                    if event["type"] != "result":
                        yield event                         # live progress
                        continue
                    yield {"type": "step", "text": "Saving your trip"}
                    trip = create_trip_from_plan(user, event["result"])
                    add_usage(usage, event["result"].get("tokens"))
                    finish_usage(usage, "done", trip=trip)
                    yield {"type": "done", "trip": TripDetailSerializer(trip).data}
            except PlannerError as exc:
                yield {"type": "error", "detail": str(exc)}
            except Exception:
                logger.exception("Plan stream failed")
                yield {"type": "error", "detail": UNEXPECTED_ERROR}
            finally:  # also runs if the browser leaves mid-stream
                if usage.status == "started":
                    finish_usage(usage, "failed")

        return sse_response(events())


class ReviseTripStreamView(APIView):
    """POST the same body as ReviseTripView; streams progress, then {"type": "done", changed_days, change_summary, trip}."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        trip = get_object_or_404(Trip.objects.prefetch_related("days__activities"), pk=pk, owner=request.user)
        serializer = ReviseRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if limited := _over_limit(request.user, "edit"):
            return limited
        req = {**trip_to_dict(trip), "instruction": serializer.validated_data["instruction"],
               "user_id": request.user.id}
        usage = start_usage(request.user, "edit", trip=trip)
        blocked = _off_topic(req, usage)  # a normal 400 before the stream starts
        if blocked:
            return blocked
        model, fallbacks = _trip_model(trip)

        def events():
            try:
                for event in stream_revision(req, provider=model, fallbacks=fallbacks,
                                             trace=usage_trace(usage, "revise_trip", streamed=True)):
                    if event["type"] != "result":
                        yield event
                        continue
                    revision = event["result"]
                    yield {"type": "step", "text": "Saving your changes"}
                    apply_revision(trip, revision)
                    add_usage(usage, revision.get("tokens"))
                    finish_usage(usage, "done")
                    updated = Trip.objects.prefetch_related("days__activities").get(pk=trip.pk)
                    yield {
                        "type": "done",
                        "changed_days": revision["changed_days"],
                        "change_summary": revision["change_summary"],
                        "trip": TripDetailSerializer(updated).data,
                    }
            except PlannerError as exc:
                yield {"type": "error", "detail": str(exc)}
            except Exception:
                logger.exception("Revise stream failed")
                yield {"type": "error", "detail": UNEXPECTED_ERROR}
            finally:
                if usage.status == "started":
                    finish_usage(usage, "failed")

        return sse_response(events())


class AIUsageView(APIView):
    """GET today's AI use and what's left, e.g. for "Today: $0.04 of $1.00 · 9 of 10 plans left this hour"."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(usage_summary(request.user))


# --- Model picker ---

class ModelChoicesView(APIView):
    """GET the models users may pick on Plan a trip: {"default", "mode", "models": [{id, label, ...}]}."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        default = default_choice()
        return Response({
            "default": default.id if default else "",
            "mode": settings.PLANNER_MODE,    # the picker is hidden in "stub" mode
            "models": [
                {"id": c.id, "label": c.label, "model": c.model, "provider": c.provider,
                 "default": bool(default and c.id == default.id)}
                for c in model_choices()
            ],
        })


def _over_limit(user, kind: str) -> Response | None:
    """Phase 3: 429 Too Many Requests when the user is over an hourly limit or today's AI allowance."""
    try:
        check_limits(user, kind)
    except LimitReached as exc:
        return Response({"detail": exc.message, "retry_after": exc.retry_after},
                        status=status.HTTP_429_TOO_MANY_REQUESTS, headers={"Retry-After": str(exc.retry_after)})
    return None


def _off_topic(req: dict, usage) -> Response | None:
    """Phase 3 guardrail: refuse edit requests that aren't about the trip, before the agent runs."""
    tokens: dict = {}
    try:
        check_edit_topic(req["instruction"], req["destination"], tokens=tokens,
                         trace=trace_config("edit_topic_check", tags=["edit", "guardrail", "web"],
                                            metadata={"usage_id": usage.id, "user_id": usage.user_id,
                                                      "trip_id": usage.trip_id}))
    except GuardrailError as exc:
        add_usage(usage, tokens)              # the check itself still cost a little
        finish_usage(usage, "blocked")
        return Response({"instruction": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
    add_usage(usage, tokens)
    return None


def _trip_model(trip: Trip) -> tuple[str | None, list[str] | None]:
    """Edits use the model that planned the trip (Phase 3), backed up by the default chain."""
    choice = choice_for_trip(trip.planned_with)
    return (choice.id, fallbacks_for(choice.id)) if choice else (None, None)


def _split_model(validated: dict, user) -> tuple[dict, str | None, list[str] | None]:
    """
    Takes the picked model out of the request: (req for the planner, main model, its backups).
    Adds user_id, so the agent searches only this user's guides (Step A8).
    """
    req = {**validated, "user_id": user.id}
    model = req.pop("model", "") or None
    return req, model, fallbacks_for(model) if model else None
