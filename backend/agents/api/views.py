import logging

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.models import Trip
from trips.serializers import TripDetailSerializer
from trips.services import apply_revision, create_trip_from_plan, trip_to_dict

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

        try:
            plan = build_plan(serializer.validated_data)    # 1. the AI (or stub) makes a plan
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

        req = {**trip_to_dict(trip), "instruction": serializer.validated_data["instruction"]}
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
        user, req = request.user, serializer.validated_data

        def events():
            try:
                for event in stream_plan(req):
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
        req = {**trip_to_dict(trip), "instruction": serializer.validated_data["instruction"]}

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
