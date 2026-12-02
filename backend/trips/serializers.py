from rest_framework import serializers

from .models import Activity, Day, Review, Trip
from .sources import trip_sources


class ActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Activity
        fields = ["id", "order", "time_of_day", "name", "description", "location", "category", "estimated_cost"]


class DaySerializer(serializers.ModelSerializer):
    activities = ActivitySerializer(many=True, read_only=True)

    class Meta:
        model = Day
        fields = ["id", "day_number", "title", "notes", "weather", "activities"]


class TripListSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    avg_rating = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = [
            "id", "title", "destination", "num_days", "travelers", "budget", "total_cost",
            "is_public", "owner_username", "avg_rating", "is_favorite", "created_at",
        ]
        read_only_fields = ["num_days", "total_cost", "created_at"]

    def get_avg_rating(self, obj):
        value = getattr(obj, "avg_rating", None)
        return round(value, 1) if value is not None else None

    def get_is_favorite(self, obj):
        return bool(getattr(obj, "is_favorite", False))


class TripDetailSerializer(TripListSerializer):
    days = DaySerializer(many=True, read_only=True)
    sources = serializers.SerializerMethodField()  # guides the plan cites (Step A8b)

    class Meta(TripListSerializer.Meta):
        fields = TripListSerializer.Meta.fields + [
            "start_date", "interests", "summary", "planned_with", "days", "sources", "updated_at",
        ]

    def get_sources(self, obj):
        return trip_sources(obj)


class ReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "username", "rating", "comment", "created_at"]
