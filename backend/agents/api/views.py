from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.models import Trip
from trips.serializers import TripDetailSerializer
from trips.services import apply_revision, create_trip_from_plan, trip_to_dict

from agents.planner import PlannerError, build_plan, revise_plan

from .serializers import PlanRequestSerializer, ReviseRequestSerializer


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
