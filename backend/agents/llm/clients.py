"""
One place that creates the chat models (LLMs) used by WanderForge.

Every agent step calls get_llm("openai") or get_llm("gemini") instead of building
clients itself. Keys and model names come from settings (which read backend/.env).
"""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from langchain_core.language_models.chat_models import BaseChatModel

PROVIDERS = ("openai", "gemini")


def _require(value: str, name: str) -> str:
    """Fail early with a clear message when a setting is missing from .env."""
    if not value:
        hint = " Run `python manage.py list_models` to see the models your key can use." if "MODEL" in name else ""
        raise ImproperlyConfigured(f"{name} is not set in backend/.env.{hint}")
    return value


def get_openai_llm(temperature: float | None = None) -> BaseChatModel:
    """OpenAI chat model, e.g. for planning and writing the itinerary."""
    from langchain_openai import ChatOpenAI  # imported here so Django starts fast

    options = {}
    if temperature is not None:  # some newer OpenAI models only accept the default temperature
        options["temperature"] = temperature

    return ChatOpenAI(
        model=_require(settings.OPENAI_MODEL, "OPENAI_MODEL"),
        api_key=_require(settings.OPENAI_API_KEY, "OPENAI_API_KEY"),
        timeout=settings.LLM_TIMEOUT_SECONDS,
        max_retries=settings.LLM_MAX_RETRIES,
        **options,
    )


def get_gemini_llm(temperature: float | None = None) -> BaseChatModel:
    """Google Gemini chat model, e.g. for research and as a fallback."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    options = {}
    if temperature is not None:
        options["temperature"] = temperature

    return ChatGoogleGenerativeAI(
        model=_require(settings.GEMINI_MODEL, "GEMINI_MODEL"),
        google_api_key=_require(settings.GEMINI_API_KEY, "GEMINI_API_KEY"),
        timeout=settings.LLM_TIMEOUT_SECONDS,
        max_retries=settings.LLM_MAX_RETRIES,
        **options,
    )


def get_llm(provider: str = "openai", temperature: float | None = None) -> BaseChatModel:
    """get_llm("openai") or get_llm("gemini"). Both return the same LangChain interface."""
    if provider == "openai":
        return get_openai_llm(temperature)
    if provider == "gemini":
        return get_gemini_llm(temperature)
    raise ValueError(f"Unknown provider {provider!r}. Use one of: {', '.join(PROVIDERS)}")


def model_name(provider: str) -> str:
    """The model configured for a provider, for logs and output."""
    return settings.OPENAI_MODEL if provider == "openai" else settings.GEMINI_MODEL
