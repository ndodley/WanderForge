from django.contrib import admin
from django.utils.html import format_html

from .models import AIUsage
from .tracing import trace_url


@admin.register(AIUsage)
class AIUsageAdmin(admin.ModelAdmin):
    """Who used the AI, for what, what it cost (Phase 3), and a link to the run's LangSmith recording."""

    list_display = ("created_at", "user", "kind", "status", "models_used", "input_tokens", "output_tokens", "cost_usd",
                    "trace")
    list_filter = ("kind", "status", "created_at")
    search_fields = ("user__email", "user__username", "models_used", "trace_id")
    readonly_fields = [f.name for f in AIUsage._meta.fields] + ["trace"]

    @admin.display(description="Trace")
    def trace(self, usage):
        """"Open trace" when TRACING_PROJECT_URL is set; otherwise the id, to search for in LangSmith."""
        if not usage.trace_id:
            return "-"
        url = trace_url(usage.trace_id)
        if url:
            return format_html('<a href="{}" target="_blank" rel="noopener">Open trace</a>', url)
        return str(usage.trace_id)
