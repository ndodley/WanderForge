"""
Embeddings (Step A8): text -> 384 numbers that describe its meaning.

Uses BAAI/bge-small-en-v1.5 from Hugging Face, running locally (free, no API key). The model is
downloaded once (about 130 MB) into the Hugging Face cache the first time it is needed.

    embed_passages(["Kennin-ji is quietest before 9am"])  -> [[0.03, -0.11, ...]]   (guide chunks)
    embed_query("quiet temples early morning")             -> [0.02, -0.09, ...]     (a question)

bge models add a short instruction in front of questions (not passages) for better search results.
Use the SAME model for passages and questions; numbers from different models can't be compared.
"""

import logging
import ssl
from functools import lru_cache

import truststore
from django.conf import settings

logger = logging.getLogger(__name__)

QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def get_embedder():
    """Load the model once per server process (a few seconds), then reuse it."""
    _use_system_certificates()
    # Imported here so Django starts fast; PyTorch only loads when guides are used.
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
    except ImportError as exc:  # a slim Docker build (WITH_GUIDES=false) leaves out PyTorch
        from .ingest import GuideError

        raise GuideError("Travel guides aren't available in this installation (built without the "
                         "embedding model).") from exc

    logger.info("Loading embedding model %s", settings.GUIDE_EMBEDDING_MODEL)
    return HuggingFaceEmbeddings(
        model_name=settings.GUIDE_EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
        query_encode_kwargs={"normalize_embeddings": True, "prompt": QUERY_INSTRUCTION},
    )


def embed_passages(texts: list[str]) -> list[list[float]]:
    return get_embedder().embed_documents(texts)


def embed_query(text: str) -> list[float]:
    return get_embedder().embed_query(text)


def _use_system_certificates() -> None:
    """
    Download the model with the operating system's trusted certificates (like agents/integrations/http.py),
    so an antivirus or company network that inspects HTTPS doesn't break it. Verification stays ON.
    """
    try:
        import httpx2
        from huggingface_hub import set_client_factory
        from huggingface_hub.utils._http import hf_request_event_hook
    except ImportError:  # a different huggingface_hub version: keep its default client
        return
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    set_client_factory(lambda: httpx2.Client(
        event_hooks={"request": [hf_request_event_hook]}, follow_redirects=True, timeout=None, verify=context,
    ))
