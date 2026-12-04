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
from agents.llm.choices import default_choice, fallbacks_for, model_choices
from agents.planner import PlannerError, build_plan, revise_plan, stream_plan, stream_revision

from .serializers import PlanRequestSerializer, ReviseRequestSerializer
from .streaming import sse_response

logger = logging.getLogger(__name__)


class PlanTripView(APIView):
    """POST a trip request -> the planner builds a plan -> it is saved -> the new trip is returned."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)          # 400 if the request is invalid

        req, model, fallbacks = _split_model(serializer.validated_data, request.user)
        try:
            plan = build_plan(req, provider=model, fallbacks=fallbacks)   # 1. the AI (or stub) makes a plan
        except PlannerError as exc:
            # 502 Bad Gateway: our server is fine, but the AI service it depends on failed.
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        trip = create_trip_from_plan(request.user, plan)    # 2. save it (same function as seed_trips)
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

        req = {**trip_to_dict(trip), "instruction": serializer.validated_data["instruction"],
               "user_id": request.user.id}  # whose guides the agent may search (Step A8)
        blocked = _off_topic(req)
        if blocked:
            return blocked
        try:
            revision = revise_plan(req)                     # 1. the AI changes some days
        except PlannerError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        apply_revision(trip, revision)                      # 2. replace only those days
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
    or {"type": "error", "detail"}. Invalid input still returns a normal 400.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)          # 400 before the stream starts
        user = request.user
        req, model, fallbacks = _split_model(serializer.validated_data, user)

        def events():
            try:
                for event in stream_plan(req, provider=model, fallbacks=fallbacks):
                    if event["type"] != "result":
                        yield event                         # live progress
                        continue
                    yield {"type": "step", "text": "Saving your trip"}
                    trip = create_trip_from_plan(user, event["result"])
                    yield {"type": "done", "trip": TripDetailSerializer(trip).data}
            except PlannerError as exc:
                yield {"type": "error", "detail": str(exc)}
            except Exception:
                logger.exception("Plan stream failed")
                yield {"type": "error", "detail": UNEXPECTED_ERROR}

        return sse_response(events())


class ReviseTripStreamView(APIView):
    """POST the same body as ReviseTripView; streams progress, then {"type": "done", changed_days, change_summary, trip}."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        trip = get_object_or_404(Trip.objects.prefetch_related("days__activities"), pk=pk, owner=request.user)
        serializer = ReviseRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        req = {**trip_to_dict(trip), "instruction": serializer.validated_data["instruction"],
               "user_id": request.user.id}
        blocked = _off_topic(req)  # a normal 400 before the stream starts
        if blocked:
            return blocked

        def events():
            try:
                for event in stream_revision(req):
                    if event["type"] != "result":
                        yield event
                        continue
                    revision = event["result"]
                    yield {"type": "step", "text": "Saving your changes"}
                    apply_revision(trip, revision)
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

        return sse_response(events())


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


def _off_topic(req: dict) -> Response | None:
    """Phase 3 guardrail: refuse edit requests that aren't about the trip, before the agent runs."""
    try:
        check_edit_topic(req["instruction"], req["destination"])
    except GuardrailError as exc:
        return Response({"instruction": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
    return None


def _split_model(validated: dict, user) -> tuple[dict, str | None, list[str] | None]:
    """
    Takes the picked model out of the request: (req for the planner, main model, its backups).
    Adds user_id, so the agent searches only this user's guides (Step A8).
    """
    req = {**validated, "user_id": user.id}
    model = req.pop("model", "") or None
    return req, model, fallbacks_for(model) if model else None
