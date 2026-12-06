"""
Models users may pick on Plan a trip (model picker). Only models listed here can be chosen, so
nobody can send an unknown or expensive model name from the browser.

PLANNER_MODEL_CHOICES in .env, e.g. "openai:gpt-6-luna,gemini:gemini-3.6-flash,openai:gpt-5.4-mini".
Empty = the planner's own chain (PLANNER_PROVIDER, then PLANNER_FALLBACKS).
Models whose provider has no API key in .env are left out.

The chosen model becomes the main model; the default chain still backs it up:
    choose gemini-3.6-flash  ->  gemini-3.6-flash -> gpt-6-luna -> gpt-5.4-mini
"""

from dataclasses import dataclass

from django.conf import settings

from .clients import PROVIDERS, model_name

PROVIDER_NAMES = {"openai": "OpenAI", "gemini": "Google"}


@dataclass(frozen=True)
class ModelChoice:
    provider: str  # "openai"
    model: str     # "gpt-6-luna"

    @property
    def id(self) -> str:
        return f"{self.provider}:{self.model}"   # what the browser sends back

    @property
    def label(self) -> str:
        return f"{self.model} · {PROVIDER_NAMES.get(self.provider, self.provider)}"


def resolve(spec: str) -> ModelChoice | None:
    """ "gemini" -> GEMINI_MODEL, "gemini:gemini-3.6-flash" -> that model, unknown -> None."""
    provider, _, model = spec.strip().partition(":")
    if provider not in PROVIDERS:
        return None
    model = model.strip() or model_name(provider)
    return ModelChoice(provider, model) if model else None


def default_choice() -> ModelChoice | None:
    return resolve(settings.PLANNER_PROVIDER)


def model_choices() -> list[ModelChoice]:
    """The models shown in the picker, default first, without duplicates or unconfigured providers."""
    specs = settings.PLANNER_MODEL_CHOICES or [settings.PLANNER_PROVIDER, *settings.PLANNER_FALLBACKS]
    keys = {"openai": settings.OPENAI_API_KEY, "gemini": settings.GEMINI_API_KEY}
    default = default_choice()
    choices: list[ModelChoice] = [default] if default and keys.get(default.provider) else []
    for spec in specs:
        choice = resolve(spec)
        if choice and keys.get(choice.provider) and choice not in choices:
            choices.append(choice)
    return choices


def fallbacks_for(choice_id: str) -> list[str] | None:
    """Backups for a chosen model: the default chain (duplicates are skipped later by build_chain)."""
    default = default_choice()
    if default and choice_id == default.id:
        return None  # the normal chain
    return [settings.PLANNER_PROVIDER, *settings.PLANNER_FALLBACKS]


def choice_for_trip(planned_with: str) -> ModelChoice | None:
    """
    The model an edit should use: the one that planned the trip, if it can still be picked (Phase 3).
    planned_with is saved on the trip, e.g. "gpt-5.4-mini" or "gpt-6-luna → gpt-5.4-mini" (the last one
    wrote the plan). Empty (stub or seed trips) or no longer available -> None, so the default chain is used.
    """
    model = planned_with.split("→")[-1].strip()
    return next((c for c in model_choices() if c.model == model), None) if model else None
