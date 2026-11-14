from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.serializers import TripDetailSerializer
from trips.services import create_trip_from_plan

from .planner import build_plan
from .serializers import PlanRequestSerializer


class PlanTripView(APIView):
    """POST a trip request -> the planner builds a plan -> it is saved -> the new trip is returned."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)          # 400 if the request is invalid

        plan = build_plan(serializer.validated_data)        # 1. the "AI" makes a plan (stub for now)
        trip = create_trip_from_plan(request.user, plan)    # 2. save it (same function as seed_trips)
        return Response(TripDetailSerializer(trip).data, status=status.HTTP_201_CREATED)  # 3. return it
