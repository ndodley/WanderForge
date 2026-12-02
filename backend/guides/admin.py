from django.contrib import admin

from .models import Guide, GuideChunk


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ["title", "destination", "owner", "page_count", "chunk_count", "created_at"]
    list_filter = ["destination"]
    search_fields = ["title", "destination", "owner__email"]


@admin.register(GuideChunk)
class GuideChunkAdmin(admin.ModelAdmin):
    list_display = ["guide", "page", "position", "short_text"]
    list_filter = ["guide"]
    search_fields = ["text"]
    exclude = ["embedding"]  # 384 numbers are not useful to read

    @admin.display(description="text")
    def short_text(self, chunk):
        return chunk.text[:100]
