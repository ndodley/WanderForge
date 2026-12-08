"""
Tracing (Phase 3): every agent run can be recorded in LangSmith, LangChain's monitoring service.

LangChain and LangGraph send the recording themselves when tracing is switched on in backend/.env:
    LANGSMITH_TRACING=true
    LANGSMITH_API_KEY=lsv2_...           (never commit it; .env only)
    LANGSMITH_PROJECT=wanderforge-dev
This file only gives each run a clear name, tags and metadata, so runs are easy to find, e.g.

    create_trip   tags: plan, web, openai:gpt-6-luna   metadata: user_id=3, usage_id=42, trip_id=18

Only ids go into metadata, never e-mail addresses. Tests and CI never send anything (see settings.py).
"""

import uuid

from django.conf import settings


def tracing_enabled() -> bool:
    """True when LangSmith tracing is switched on (LANGSMITH_TRACING=true in .env)."""
    from langsmith.utils import tracing_is_enabled

    return bool(tracing_is_enabled())


def use_system_certificates_for_tracing() -> bool:
    """
    Upload traces using the operating system's trusted certificates (Windows' certificate store).

    LangSmith's uploader checks HTTPS certificates against Python's built-in list. When an antivirus or
    company network inspects HTTPS, its certificate is trusted by Windows but not by that list, so every
    upload fails with "CERTIFICATE_VERIFY_FAILED". truststore makes Python ask Windows instead, like
    agents/integrations/http.py and guides/rag/embeddings.py already do. Verification stays ON.

    LangSmith replaces custom connection settings on its client, so this uses truststore's
    process-wide switch (recommended by truststore for applications). Only when tracing is on.
    Called once at start-up (agents/apps.py). Returns True if it was switched on.
    """
    if not tracing_enabled():
        return False
    import truststore

    truststore.inject_into_ssl()
    return True


def new_trace_id() -> uuid.UUID | None:
    """An id for the next run's recording, or None when tracing is off (nothing would be recorded)."""
    return uuid.uuid4() if tracing_enabled() else None


def trace_config(name: str, tags=(), metadata: dict | None = None, run_id=None) -> dict:
    """
    LangChain run settings: what the run is called and how to find it later.
    Empty tags and empty metadata values are left out.

    trace_config("create_trip", tags=["plan", "web"], metadata={"user_id": 3})
      -> {"run_name": "create_trip", "tags": ["plan", "web"], "metadata": {"user_id": 3}}
    """
    config = {
        "run_name": name,
        "tags": list(dict.fromkeys(t for t in tags if t)),  # no duplicates, order kept
        "metadata": {key: value for key, value in (metadata or {}).items() if value not in (None, "")},
    }
    if run_id:
        config["run_id"] = run_id  # the recording gets this id, so the app can link to it
    return config


def with_trace(base: dict, trace: dict | None, **extra_metadata) -> dict:
    """Adds a trace config (and extra metadata such as the model chain) to a LangGraph config."""
    if not trace:
        return base
    return {**base, **trace, "metadata": {**trace.get("metadata", {}), **extra_metadata}}


def usage_trace(usage, name: str, **metadata) -> dict:
    """Trace settings for a plan or edit from the website, tied to its AIUsage row (cost + trace in one place)."""
    return trace_config(
        name,
        tags=[usage.kind, "web"],
        metadata={"usage_id": usage.id, "user_id": usage.user_id, "trip_id": usage.trip_id, **metadata},
        run_id=usage.trace_id,
    )


def trace_url(trace_id) -> str:
    """
    Link to one recording in LangSmith, or "" if TRACING_PROJECT_URL isn't set.
    TRACING_PROJECT_URL is the project's address copied from the browser,
    e.g. https://smith.langchain.com/o/<org-id>/projects/p/<project-id>
    """
    base = settings.TRACING_PROJECT_URL.rstrip("/")
    return f"{base}/r/{trace_id}?poll=true" if base and trace_id else ""
