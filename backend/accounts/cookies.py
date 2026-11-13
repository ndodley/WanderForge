"""Helpers for the hybrid JWT refresh-token cookie."""
from django.conf import settings
from rest_framework_simplejwt.settings import api_settings


def set_refresh_cookie(response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.AUTH_REFRESH_COOKIE,
        value=refresh_token,
        max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
        httponly=True,                                # JavaScript can't read it
        secure=settings.AUTH_COOKIE_SECURE,           # HTTPS-only in production
        samesite=settings.AUTH_COOKIE_SAMESITE,       # "Lax"
        path=settings.AUTH_REFRESH_COOKIE_PATH,       # only sent to /api/auth/
    )


def clear_refresh_cookie(response) -> None:
    response.delete_cookie(
        key=settings.AUTH_REFRESH_COOKIE,
        path=settings.AUTH_REFRESH_COOKIE_PATH,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def get_refresh_cookie(request) -> str | None:
    return request.COOKIES.get(settings.AUTH_REFRESH_COOKIE)
