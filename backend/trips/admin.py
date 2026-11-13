from django.contrib import admin

from .models import Activity, Day, Favorite, Review, Trip


class DayInline(admin.TabularInline):
    model = Day
    extra = 0


class ActivityInline(admin.TabularInline):
    model = Activity
    extra = 0


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ("title", "destination", "owner", "num_days", "budget", "total_cost", "is_public")
    list_filter = ("is_public",)
    search_fields = ("title", "destination")
    inlines = [DayInline]


@admin.register(Day)
class DayAdmin(admin.ModelAdmin):
    list_display = ("trip", "day_number", "title")
    inlines = [ActivityInline]


admin.site.register(Favorite)
admin.site.register(Review)
