"""
Fallback models (Step A5): if one LLM fails, try the next one.

PLANNER_PROVIDER picks the main model; PLANNER_FALLBACKS in .env lists backups, tried in order:

    PLANNER_FALLBACKS=gemini,gemini:gemini-3.7-flash
        "gemini"                   -> the GEMINI_MODEL from .env
        "gemini:gemini-3.7-flash"  -> that exact Gemini model

    gpt-6-luna --fails--> gemini-3.8-flash --fails--> gemini-3.7-flash --fails--> PlannerError (502)

LangChain has llm.with_fallbacks([...]) for this, but it doesn't say WHICH model failed or why.
This small version logs every switch, e.g. "openai · gpt-6-luna failed (503 busy); trying gemini · gemini-3.8-flash".
"""

import logging
import re
from dataclasses import dataclass
from typing import Callable

from django.conf import settings
from langchain_core.language_models.chat_models import BaseChatModel

from .clients import PROVIDERS, get_llm, model_name

logger = logging.getLogger(__name__)


@dataclass
class ModelOption:
    label: str          # "openai · gpt-6-luna", shown in logs and plan_trip
    llm: BaseChatModel  # the LangChain chat model


def build_chain(primary: str, fallbacks: list[str] | None = None, temperature: float | None = None) -> list[ModelOption]:
    """
    The main model first, then each configured backup (duplicates skipped).

    Every model except the last gets LLM_RETRIES_BEFORE_FALLBACK retries (default 0), so a busy
    model hands over to the next one right away instead of retrying for minutes.
    A backup that isn't configured (no key or model in .env) is skipped with a warning.
    """
    specs = [primary, *(settings.PLANNER_FALLBACKS if fallbacks is None else fallbacks)]
    targets: list[tuple[str, str]] = []
    for spec in specs:
        provider, _, model = spec.strip().partition(":")
        if provider not in PROVIDERS:
            logger.warning("Ignoring unknown model %r (use openai, gemini or gemini:<model>)", spec)
            continue
        target = (provider, model.strip() or model_name(provider))
        if target not in targets:
            targets.append(target)

    configured = []
    for i, (provider, model) in enumerate(targets):
        try:
            llm = get_llm(provider, temperature, model=model or None, max_retries=settings.LLM_RETRIES_BEFORE_FALLBACK)
        except Exception as exc:
            if i == 0:
                raise  # the main model must be configured
            logger.warning("Fallback %s · %s skipped: %s", provider, model or "?", exc)
            continue
        configured.append((provider, model, llm))

    # The last model has no backup, so it gets the normal retries (LLM_MAX_RETRIES).
    provider, model, _ = configured[-1]
    configured[-1] = (provider, model, get_llm(provider, temperature, model=model or None))
    return [ModelOption(f"{provider} · {model}", llm) for provider, model, llm in configured]


def invoke_with_fallback(agents: list[tuple[str, object]], messages: list, start: int = 0,
                         on_failure: Callable[[str, str, str | None], None] | None = None):
    """
    Try each (label, agent) from `start`. Returns (reply, index of the model that answered).
    Raises the last error if every model fails.
    on_failure(label, reason, next_label) is called for each failed model (Step A7 live progress).
    """
    last_error = None
    for i in range(start, len(agents)):
        label, agent = agents[i]
        try:
            return agent.invoke(messages), i
        except Exception as exc:  # outage, 503 busy, 429 rate limit, timeout, bad key...
            last_error = exc
            next_label = agents[i + 1][0] if i + 1 < len(agents) else None
            reason = describe_error(exc)
            logger.warning("%s failed (%s); %s", label, reason,
                           f"trying {next_label}" if next_label else "no fallback left")
            if on_failure:
                on_failure(label, reason, next_label)
    raise last_error


def describe_error(exc: Exception) -> str:
    """Short, human-readable reason, e.g. "503 busy" or "timed out"."""
    code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    meaning = {400: "bad request", 401: "bad API key", 403: "no access", 404: "model not found",
               429: "rate limited", 500: "server error", 503: "busy, high demand", 504: "provider timed out"}
    if isinstance(code, int):
        return f"{code} {meaning.get(code, 'error')}"
    # Google's errors keep the code in the text, e.g. "... 400 INVALID_ARGUMENT ..." or "503 UNAVAILABLE".
    match = re.search(r"\b([45]\d\d) [A-Z_]{4,}", str(exc))
    if match:
        code = int(match.group(1))
        hint = " (check the API key)" if code == 400 and "API key" in str(exc) else ""
        return f"{code} {meaning.get(code, 'error')}{hint}"
    if "NotFound" in type(exc).__name__:  # e.g. GoogleModelNotFoundError: retired or unknown model
        return "404 model not found"
    if "timeout" in type(exc).__name__.lower() or "timed out" in str(exc).lower():
        return "timed out"
    return f"{type(exc).__name__}: {str(exc)[:120]}"
