from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Trip(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trips")
    title = models.CharField(max_length=200)
    destination = models.CharField(max_length=200)
    start_date = models.DateField(null=True, blank=True)
    num_days = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(14)])
    travelers = models.PositiveSmallIntegerField(default=1)
    budget = models.DecimalField(max_digits=10, decimal_places=2)
    interests = models.CharField(max_length=300, blank=True)
    summary = models.TextField(blank=True)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    planned_with = models.CharField(max_length=200, blank=True)  # AI model(s), e.g. "gpt-6-luna"; empty for stub/seed trips
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.destination})"


class Day(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="days")
    day_number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    weather = models.CharField(max_length=120, blank=True)  # e.g. "Light rain, 4–9°C (39–48°F)" from the weather tool

    class Meta:
        ordering = ["day_number"]
        constraints = [
            models.UniqueConstraint(fields=["trip", "day_number"], name="unique_day_per_trip"),
        ]

    def __str__(self):
        return f"{self.trip.title} - Day {self.day_number}"


class Activity(models.Model):
    class TimeOfDay(models.TextChoices):
        MORNING = "morning", "Morning"
        AFTERNOON = "afternoon", "Afternoon"
        EVENING = "evening", "Evening"

    class Category(models.TextChoices):
        SIGHTSEEING = "sightseeing", "Sightseeing"
        FOOD = "food", "Food"
        CULTURE = "culture", "Culture"
        SHOPPING = "shopping", "Shopping"
        NATURE = "nature", "Nature"
        NIGHTLIFE = "nightlife", "Nightlife"
        OTHER = "other", "Other"

    day = models.ForeignKey(Day, on_delete=models.CASCADE, related_name="activities")
    order = models.PositiveSmallIntegerField(default=1)
    time_of_day = models.CharField(max_length=10, choices=TimeOfDay.choices, default=TimeOfDay.MORNING)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    estimated_cost = models.DecimalField(max_digits=8, decimal_places=2, default=0)  # for the whole group

    class Meta:
        ordering = ["order"]
        verbose_name_plural = "activities"  # admin shows "Activities", not "Activitys"

    def __str__(self):
        return self.name


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="favorites")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "trip"], name="unique_favorite")]


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "trip"], name="one_review_per_user")]
