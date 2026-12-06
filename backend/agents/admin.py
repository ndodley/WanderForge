from django.contrib import admin

from .models import AIUsage


@admin.register(AIUsage)
class AIUsageAdmin(admin.ModelAdmin):
    """Who used the AI, for what, and what it cost (Phase 3)."""

    list_display = ("created_at", "user", "kind", "status", "models_used", "input_tokens", "output_tokens", "cost_usd")
    list_filter = ("kind", "status", "created_at")
    search_fields = ("user__email", "user__username", "models_used")
    readonly_fields = [f.name for f in AIUsage._meta.fields]
