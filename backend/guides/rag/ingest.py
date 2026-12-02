"""
Ingest (Step A8): PDF -> pages -> chunks -> embeddings -> GuideChunk rows. Runs once per uploaded guide.

    read_pdf_pages(file)     ["Kyoto was the capital of Japan ...", ...]   one string per page
    split_pages(pages)       [Chunk(page=1, text="Kyoto was ..."), ...]    about 800 characters each
    save_guide(...)          embeds every chunk and saves the Guide with its chunks

Chunks never cross a page, so every passage keeps the page number the planner cites.
"""

import re
from collections import Counter
from dataclasses import dataclass

from django.db import transaction
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from ..models import Guide, GuideChunk
from . import embeddings

CHUNK_SIZE = 800       # characters: about one or two paragraphs, small enough to be about one thing
CHUNK_OVERLAP = 100    # repeated between neighbors, so a sentence cut at the edge is not lost
MIN_CHUNK_LENGTH = 40  # skip scraps like page footers
MAX_PAGES = 300

# Prefer to split between sentences, then between words.
_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
    separators=[". ", "? ", "! ", "; ", ", ", " ", ""], keep_separator="end",
)


class GuideError(Exception):
    """A problem with the uploaded file; the message is safe to show to the user."""


@dataclass
class Chunk:
    page: int
    text: str


def read_pdf_pages(file) -> list[str]:
    """Text of each page (file: a path or an open file). Whitespace is tidied; empty pages stay empty."""
    try:
        reader = PdfReader(file)
    except (PdfReadError, ValueError) as exc:
        raise GuideError("This file is not a readable PDF.") from exc
    if reader.is_encrypted:
        raise GuideError("This PDF is password-protected.")
    if len(reader.pages) > MAX_PAGES:
        raise GuideError(f"This PDF has {len(reader.pages)} pages; the limit is {MAX_PAGES}.")
    pages = remove_repeated_lines([(page.extract_text() or "").splitlines() for page in reader.pages])
    return [re.sub(r"\s+", " ", " ".join(lines)).strip() for lines in pages]


def remove_repeated_lines(pages: list[list[str]]) -> list[list[str]]:
    """
    Drops headers and footers: lines that repeat on most pages, ignoring numbers, e.g. a browser's
    "11/30/26, 7:05 PM Kyoto – Travel guide at Wikivoyage" and "https://en.wikivoyage.org/wiki/Kyoto 6/23".
    They carry no meaning and would only add noise to the embeddings.
    """
    if len(pages) < 3:
        return pages
    shape = lambda line: re.sub(r"\d+", "#", line.strip())  # noqa: E731 ("6/23" and "7/23" look the same)
    counts = Counter(s for lines in pages for s in {shape(line) for line in lines if line.strip()})
    repeated = {s for s, n in counts.items() if n >= len(pages) * 0.6}
    return [[line for line in lines if shape(line) not in repeated] for lines in pages]


def split_pages(pages: list[str]) -> list[Chunk]:
    chunks = []
    for number, text in enumerate(pages, start=1):
        for piece in _splitter.split_text(text):
            piece = piece.strip()
            if len(piece) >= MIN_CHUNK_LENGTH:
                chunks.append(Chunk(page=number, text=piece))
    return chunks


def save_guide(owner, title: str, pages: list[str], destination: str = "", file_name: str = "",
               source_url: str = "", license: str = "") -> Guide:
    """Split, embed and save. Raises GuideError if there is no text to search."""
    chunks = split_pages(pages)
    if not chunks:
        raise GuideError("No text found in this PDF. Scanned pages (images) can't be searched yet.")

    vectors = embeddings.embed_passages([chunk.text for chunk in chunks])  # the slow part, done before saving

    with transaction.atomic():  # all or nothing: never a guide with half its chunks
        guide = Guide.objects.create(
            owner=owner, title=title[:200], destination=destination[:120], file_name=file_name[:255],
            page_count=len(pages), chunk_count=len(chunks),
            source_url=source_url[:500], license=license[:100],
        )
        GuideChunk.objects.bulk_create(
            [GuideChunk(guide=guide, page=chunk.page, position=i, text=chunk.text, embedding=vector)
             for i, (chunk, vector) in enumerate(zip(chunks, vectors))],
            batch_size=500,
        )
    return guide


def ingest_pdf(owner, file, title: str, destination: str = "", file_name: str = "",
               source_url: str = "", license: str = "") -> Guide:
    """Upload entry point: read the PDF, then save_guide()."""
    return save_guide(owner, title, read_pdf_pages(file), destination, file_name, source_url, license)


def title_from_file_name(file_name: str) -> str:
    """"Kyoto_Wikivoyage.pdf" -> "Kyoto Wikivoyage"."""
    stem = re.sub(r"\.pdf$", "", file_name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1], flags=re.IGNORECASE)
    return re.sub(r"[_\-]+", " ", stem).strip() or "Untitled guide"
