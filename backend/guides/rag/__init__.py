"""RAG for travel guides (Step A8): ingest PDFs, then search them by meaning."""

from .ingest import GuideError, ingest_pdf, save_guide, title_from_file_name
from .search import Passage, guide_overview, search_guides

__all__ = ["GuideError", "Passage", "guide_overview", "ingest_pdf", "save_guide", "search_guides",
           "title_from_file_name"]
