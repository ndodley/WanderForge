import logging

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Guide
from ..rag import GuideError, ingest_pdf, search_guides, title_from_file_name
from .serializers import GuideSearchSerializer, GuideSerializer, GuideUploadSerializer

logger = logging.getLogger(__name__)

MODEL_UNAVAILABLE = "The guide search model isn't available right now. Please try again in a minute."


class GuideListCreateView(APIView):
    """GET: the user's guides. POST (multipart): upload a PDF -> it is split, embedded and saved."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        return Response(GuideSerializer(Guide.objects.filter(owner=request.user), many=True).data)

    def post(self, request):
        serializer = GuideUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        file = data["file"]
        try:
            guide = ingest_pdf(request.user, file, title=data.get("title") or title_from_file_name(file.name),
                               destination=data.get("destination", ""), file_name=file.name,
                               source_url=data.get("source_url", ""), license=data.get("license", ""))
        except GuideError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception:  # e.g. the embedding model could not be downloaded
            logger.exception("Guide upload failed")
            return Response({"detail": MODEL_UNAVAILABLE}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(GuideSerializer(guide).data, status=status.HTTP_201_CREATED)


class GuideDetailView(APIView):
    """GET or DELETE one of your guides. Other people's guides return 404."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return Response(GuideSerializer(get_object_or_404(Guide, pk=pk, owner=request.user)).data)

    def delete(self, request, pk):
        get_object_or_404(Guide, pk=pk, owner=request.user).delete()  # its chunks are deleted too (CASCADE)
        return Response(status=status.HTTP_204_NO_CONTENT)


class GuideSearchView(APIView):
    """GET ?q=quiet temples -> the closest passages in your guides (to test search without the AI)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = GuideSearchSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        try:
            passages = search_guides(request.user.id, serializer.validated_data["q"], serializer.validated_data["k"])
        except Exception:
            logger.exception("Guide search failed")
            return Response({"detail": MODEL_UNAVAILABLE}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"results": [
            {"guide_id": p.guide_id, "guide": p.guide_title, "page": p.page, "distance": p.distance, "text": p.text}
            for p in passages
        ]})
