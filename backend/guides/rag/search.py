"""
Retrieve (Step A8): find the guide passages closest in meaning to a question.

    search_guides(user_id=3, query="quiet temples early morning")
    -> [Passage(guide_title="Kyoto Wikivoyage", page=5, text="Kennin-ji ...", distance=0.21), ...]

Only the user's own guides are searched; the filter is in the query, so it can't be skipped.
Cosine distance: 0 = same meaning, higher = less related.
"""

from dataclasses import dataclass

from pgvector.django import CosineDistance

from ..models import Guide, GuideChunk
from . import embeddings

DEFAULT_RESULTS = 4
MAX_RESULTS = 10
# Measured with bge-small on a Wikivoyage guide: real matches were 0.18-0.19 ("bike rental near Kyoto
# Station"), unrelated questions 0.38-0.44 ("ski resorts"). Passages beyond the cut-off are dropped.
MAX_DISTANCE = 0.32


@dataclass
class Passage:
    guide_id: int
    guide_title: str
    destination: str
    page: int
    text: str
    distance: float


def search_guides(user_id: int, query: str, k: int = DEFAULT_RESULTS,
                  max_distance: float = MAX_DISTANCE) -> list[Passage]:
    query = query.strip()
    if not query or not Guide.objects.filter(owner_id=user_id).exists():
        return []  # skip loading the model when there is nothing to search

    vector = embeddings.embed_query(query)
    rows = (
        GuideChunk.objects.filter(guide__owner_id=user_id)
        .select_related("guide")
        .annotate(distance=CosineDistance("embedding", vector))
        .order_by("distance")[: max(1, min(k, MAX_RESULTS))]
    )
    return [
        Passage(guide_id=row.guide_id, guide_title=row.guide.title, destination=row.guide.destination,
                page=row.page, text=row.text, distance=round(float(row.distance), 3))
        for row in rows
        if row.distance <= max_distance
    ]


def guide_overview(user_id: int | None, limit: int = 10) -> list[dict]:
    """The user's guides, for the planner prompt: [{"title", "destination", "pages"}]."""
    if not user_id:
        return []
    return [
        {"title": g.title, "destination": g.destination, "pages": g.page_count}
        for g in Guide.objects.filter(owner_id=user_id).only("title", "destination", "page_count")[:limit]
    ]
