"""
Travel guides for RAG (Step A8).

A Guide is one uploaded PDF. It is split into GuideChunk rows: short passages with their page
number and an embedding (384 numbers that describe the passage's meaning). pgvector stores the
embedding and finds the chunks closest in meaning to a question.

    Guide "Kyoto Wikivoyage" (23 pages)
      GuideChunk page 5:  "Kennin-ji, Kyoto's oldest Zen temple ..."   embedding [0.03, -0.11, ...]
      GuideChunk page 12: "Nishiki Market is best before noon ..."      embedding [...]
"""

from django.conf import settings
from django.db import models
from pgvector.django import HnswIndex, VectorField

# bge-small-en-v1.5 returns 384 numbers. Changing the model means re-ingesting every guide.
EMBEDDING_DIMENSIONS = 384


class Guide(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="guides")
    title = models.CharField(max_length=200)
    destination = models.CharField(max_length=120, blank=True, help_text='e.g. "Kyoto". Shown to the AI.')
    file_name = models.CharField(max_length=255, blank=True)
    # Attribution (Step A8b): shown under "Sources" on trips that cite this guide.
    source_url = models.URLField(max_length=500, blank=True, help_text="e.g. https://en.wikivoyage.org/wiki/Kyoto")
    license = models.CharField(max_length=100, blank=True, help_text='e.g. "CC BY-SA 4.0"')
    page_count = models.PositiveIntegerField(default=0)
    chunk_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.owner})"


class GuideChunk(models.Model):
    guide = models.ForeignKey(Guide, on_delete=models.CASCADE, related_name="chunks")
    page = models.PositiveIntegerField(help_text="Page number in the PDF, starting at 1")
    position = models.PositiveIntegerField(help_text="Order of the chunk in the guide")
    text = models.TextField()
    embedding = VectorField(dimensions=EMBEDDING_DIMENSIONS)

    class Meta:
        ordering = ["guide", "position"]
        indexes = [
            # HNSW: a graph index that jumps to the closest vectors instead of comparing every row.
            # vector_cosine_ops matches the CosineDistance used in rag/search.py.
            HnswIndex(name="guidechunk_embedding_hnsw", fields=["embedding"],
                      m=16, ef_construction=64, opclasses=["vector_cosine_ops"]),
        ]

    def __str__(self):
        return f"{self.guide.title}, p. {self.page}"
