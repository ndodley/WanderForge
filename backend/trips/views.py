from django.db.models import Avg, Exists, OuterRef, Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Favorite, Review, Trip
from .permissions import IsOwnerForWrites
from .serializers import ReviewSerializer, TripDetailSerializer, TripListSerializer


class TripViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsAuthenticated, IsOwnerForWrites]

    def get_queryset(self):
        user = self.request.user
        qs = (
            Trip.objects.select_related("owner")
            .prefetch_related("days__activities")
            .annotate(
                avg_rating=Avg("reviews__rating"),
                is_favorite=Exists(Favorite.objects.filter(user=user, trip=OuterRef("pk"))),
            )
            # Newest first. Must be explicit: Django ignores Meta.ordering on queries with Avg() (GROUP BY).
            .order_by("-created_at")
        )
        if self.action == "list":
            return qs.filter(owner=user)               # My Trips
        if self.action == "explore":
            return qs.filter(is_public=True)           # everyone's public trips
        if self.action == "favorites":
            return qs.filter(favorites__user=user)     # trips I saved
        return qs.filter(Q(owner=user) | Q(is_public=True))

    def get_serializer_class(self):
        if self.action in ("list", "explore", "favorites"):
            return TripListSerializer
        return TripDetailSerializer

    @action(detail=False, methods=["get"])
    def explore(self, request):
        return Response(TripListSerializer(self.get_queryset(), many=True).data)

    @action(detail=False, methods=["get"])
    def favorites(self, request):
        return Response(TripListSerializer(self.get_queryset(), many=True).data)

    @action(detail=True, methods=["post"])
    def favorite(self, request, pk=None):
        trip = self.get_object()
        fav, created = Favorite.objects.get_or_create(user=request.user, trip=trip)
        if not created:
            fav.delete()  # clicking again removes it (toggle)
        return Response({"is_favorite": created})

    @action(detail=True, methods=["get", "post"])
    def reviews(self, request, pk=None):
        trip = self.get_object()
        if request.method == "GET":
            reviews = trip.reviews.select_related("user")
            return Response(ReviewSerializer(reviews, many=True).data)

        if trip.owner_id == request.user.id:
            return Response({"detail": "You can't review your own trip."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review, _ = Review.objects.update_or_create(
            user=request.user, trip=trip, defaults=serializer.validated_data
        )
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)
