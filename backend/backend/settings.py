"""
Django settings for WanderForge.
All secrets and connection details come from backend/.env.
"""
import os
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- Core ---
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-insecure-change-me")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]
# Production (DEBUG off, e.g. in Docker) refuses to start with a made-up or example secret key.
if not DEBUG and SECRET_KEY in ("", "dev-insecure-change-me", "change-me-to-a-long-random-string"):
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a long random string when DJANGO_DEBUG=0.")

# --- Apps ---
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # Postgres-specific indexes, used by pgvector's HNSW index (Step A8)
    # Third-party
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    # WanderForge apps
    "accounts",
    "trips",
    "agents",
    "guides",
    "evals",  # Phase 3: scores the planner on fixed trips (no models, no database tables)
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "backend.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "backend.wsgi.application"
ASGI_APPLICATION = "backend.asgi.application"

# --- Database: PostgreSQL 18 + pgvector in Docker ---
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "wanderforge"),
        "USER": os.getenv("POSTGRES_USER", "postgres"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5435"),
    }
}

# --- Passwords ---
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Language and time ---
LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/New_York"
USE_I18N = True
USE_TZ = True

# --- Static and media files ---
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # `collectstatic` gathers admin CSS/JS here (done in the Docker build)
if not DEBUG:
    # Production (Docker): WhiteNoise serves the admin's CSS/JS from STATIC_ROOT, compressed (gzip/brotli).
    # In development runserver serves them itself, so WhiteNoise isn't needed there.
    MIDDLEWARE.insert(MIDDLEWARE.index("django.middleware.security.SecurityMiddleware") + 1,
                      "whitenoise.middleware.WhiteNoiseMiddleware")
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
    }
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Custom user model: log in with email (Step 3)
AUTH_USER_MODEL = "accounts.User"

# --- Frontend + CORS ---
# In development, the Vite /api proxy (Step 6) makes React and Django one site,
# so CORS is only a fallback for direct calls to :8000.
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173")
# Addresses the app is opened from. Docker adds http://localhost:8080 (docker-compose.yml).
CORS_ALLOWED_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
# Behind nginx (Docker): trust its "the visitor used HTTPS" header, so secure cookies work once HTTPS is added.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Django REST Framework ---
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "COERCE_DECIMAL_TO_STRING": False,
}

# --- JWT (hybrid: access token in memory, refresh token in an httpOnly cookie) ---
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,        # each refresh issues a new refresh token...
    "BLACKLIST_AFTER_ROTATION": True,     # ...and the old one stops working
    "UPDATE_LAST_LOGIN": True,            # records the time of each API login
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# Refresh-token cookie (used by the accounts views in Step 3)
AUTH_REFRESH_COOKIE = "wf_refresh"
AUTH_REFRESH_COOKIE_PATH = "/api/auth/"   # the browser only sends it to auth endpoints
# HTTPS-only in production. Docker on http://localhost sets AUTH_COOKIE_SECURE=0, or login wouldn't stick.
AUTH_COOKIE_SECURE = os.getenv("AUTH_COOKIE_SECURE", "0" if DEBUG else "1") == "1"
AUTH_COOKIE_SAMESITE = "Lax"              # blocks most cross-site (CSRF) use

# --- AI models (Phase 2) ---
# Keys and model names come from .env, so models can be switched without code changes.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "")   # e.g. pick one from: python manage.py list_models
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "")
LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))  # give up on a slow call after this (long trips take time)
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))            # retry network errors and rate limits
PLANNER_MODE = os.getenv("PLANNER_MODE", "ai")              # "ai" = LLM itinerary, "stub" = free placeholder plan
PLANNER_PROVIDER = os.getenv("PLANNER_PROVIDER", "openai")  # which LLM writes itineraries: "openai" or "gemini"
# Backups tried in order if the planner model fails (Step A5). "gemini" = GEMINI_MODEL; "gemini:<model>" = that model; empty = off
PLANNER_FALLBACKS = [s.strip() for s in os.getenv("PLANNER_FALLBACKS", "gemini").split(",") if s.strip()]
LLM_RETRIES_BEFORE_FALLBACK = int(os.getenv("LLM_RETRIES_BEFORE_FALLBACK", "0"))  # retries before switching to a backup
# Models users may pick on Plan a trip, e.g. "openai:gpt-6-luna,gemini:gemini-3.6-flash". Empty = the planner chain above
PLANNER_MODEL_CHOICES = [s.strip() for s in os.getenv("PLANNER_MODEL_CHOICES", "").split(",") if s.strip()]
# Guardrails (Phase 3): small model that checks "Change this trip" requests are about the trip.
# e.g. "openai:gpt-5.4-mini"; empty = PLANNER_PROVIDER
GUARDRAIL_MODEL = os.getenv("GUARDRAIL_MODEL", "")
# Cost + rate limits (Phase 3), per user; 0 = no limit. Staff users have none. Prices: agents/usage/prices.py
AI_PLANS_PER_HOUR = int(os.getenv("AI_PLANS_PER_HOUR", "10"))
AI_EDITS_PER_HOUR = int(os.getenv("AI_EDITS_PER_HOUR", "30"))
AI_DAILY_BUDGET_USD = Decimal(os.getenv("AI_DAILY_BUDGET_USD", "1.00"))  # estimated AI cost per day; resets at midnight

# --- Tracing (Phase 3): LangSmith recordings of agent runs (agents/tracing.py) ---
# LangChain reads LANGSMITH_TRACING, LANGSMITH_API_KEY and LANGSMITH_PROJECT from .env by itself.
# Tests (and CI) never send traces, even if tracing is on in .env: they use fake AIs and would only add noise.
if len(sys.argv) > 1 and sys.argv[1] == "test":
    for name in ("LANGSMITH_TRACING", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2"):
        os.environ[name] = "false"
# Optional: the LangSmith project's address from the browser, so Django admin can link to each trace,
# e.g. https://smith.langchain.com/o/<org-id>/projects/p/<project-id>
TRACING_PROJECT_URL = os.getenv("TRACING_PROJECT_URL", "")

# --- Travel guides / RAG (Step A8) ---
# Local Hugging Face embedding model (384 numbers per text). Changing it means re-ingesting every guide.
GUIDE_EMBEDDING_MODEL = os.getenv("GUIDE_EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
GUIDE_MAX_UPLOAD_MB = int(os.getenv("GUIDE_MAX_UPLOAD_MB", "10"))

# --- Logging: show planner token usage and errors in the runserver terminal ---
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "agents": {"handlers": ["console"], "level": "INFO"},
        "guides": {"handlers": ["console"], "level": "INFO"},
    },
}
