#!/bin/sh
# Starts the WanderForge backend in Docker (Phase 3): checks settings, updates the database, adds the demo
# user, then runs Gunicorn. Every start is safe to repeat: migrate and seed_trips skip what's already done.
set -e

# No secret key in backend/.env (e.g. someone just cloned the repo): make a temporary one.
case "$DJANGO_SECRET_KEY" in
  ""|"change-me-to-a-long-random-string"|"dev-insecure-change-me")
    DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
    export DJANGO_SECRET_KEY
    echo "WanderForge: no DJANGO_SECRET_KEY in backend/.env, using a temporary one (logins reset on restart)."
    ;;
esac

# No AI key: use the free stub planner, so the demo still works without anyone's API key.
if [ -z "$OPENAI_API_KEY" ] && [ -z "$GEMINI_API_KEY" ]; then
  export PLANNER_MODE=stub
  echo "WanderForge: no OPENAI_API_KEY or GEMINI_API_KEY, planning with the free stub planner (no AI)."
fi

python manage.py migrate --noinput

if [ "${DEMO_DATA:-true}" = "true" ]; then
  python manage.py seed_trips   # demo@wanderforge.dev / Demo#2026 with sample public trips
fi

# gthread workers: each live-progress stream holds one thread while the agent works (up to ~1 minute).
exec gunicorn backend.wsgi:application \
  --bind 0.0.0.0:8000 \
  --worker-class gthread \
  --workers "${GUNICORN_WORKERS:-2}" \
  --threads "${GUNICORN_THREADS:-8}" \
  --timeout 180 \
  --access-logfile -
