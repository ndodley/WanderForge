from django.conf import settings
from rest_framework import serializers

from ..models import Guide
from ..rag.search import DEFAULT_RESULTS, MAX_RESULTS


class GuideSerializer(serializers.ModelSerializer):
    class Meta:
        model = Guide
        fields = ["id", "title", "destination", "file_name", "source_url", "license",
                  "page_count", "chunk_count", "created_at"]


class GuideUploadSerializer(serializers.Serializer):
    """multipart/form-data: file (PDF); optional title, destination, source_url and license."""

    file = serializers.FileField()
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    destination = serializers.CharField(max_length=120, required=False, allow_blank=True)
    source_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    license = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate_file(self, file):
        if not file.name.lower().endswith(".pdf"):
            raise serializers.ValidationError("Upload a PDF file.")
        max_mb = settings.GUIDE_MAX_UPLOAD_MB
        if file.size > max_mb * 1024 * 1024:
            raise serializers.ValidationError(f"The file is larger than {max_mb} MB.")
        header = file.read(5)
        file.seek(0)
        if header != b"%PDF-":  # the name says .pdf, but is it really one?
            raise serializers.ValidationError("This file is not a PDF.")
        return file


class GuideSearchSerializer(serializers.Serializer):
    """GET ?q=quiet temples&k=4"""

    q = serializers.CharField(max_length=300)
    k = serializers.IntegerField(min_value=1, max_value=MAX_RESULTS, default=DEFAULT_RESULTS)
