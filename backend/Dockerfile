# WanderForge backend (Phase 3): Django + Gunicorn.  Built by docker-compose.yml at the project root.
#
#   docker compose up --build                          full build, with the travel-guide search model
#   WITH_GUIDES=false docker compose up --build        slim build: no PyTorch (~1 GB smaller), guides turned off
FROM python:3.14-slim

ARG WITH_GUIDES=true
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 1. Python packages first, so Docker can reuse this slow step when only the code changes.
#    With guides: PyTorch's CPU-only build (the default one also bundles ~3 GB of NVIDIA GPU libraries).
COPY requirements.txt ./
RUN if [ "$WITH_GUIDES" = "true" ]; then \
        pip install --index-url https://download.pytorch.org/whl/cpu \
            "torch==$(grep '^torch==' requirements.txt | cut -d= -f3)" \
        && pip install -r requirements.txt; \
    else \
        grep -vE '^(torch|sentence-transformers|langchain-huggingface)==' requirements.txt > /tmp/requirements.txt \
        && pip install -r /tmp/requirements.txt; \
    fi

# 2. The code (backend/.dockerignore keeps .env, .venv and caches out of the image).
COPY . .

# 3. Admin CSS/JS into staticfiles/ (WhiteNoise serves them). Placeholder key: nothing secret is used here.
RUN DJANGO_DEBUG=0 DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --noinput \
    && sed -i 's/\r$//' docker/entrypoint.sh \
    && chmod +x docker/entrypoint.sh \
    && useradd --create-home app \
    && mkdir -p /home/app/.cache/huggingface \
    && chown -R app:app /app /home/app

# Run as a normal user, not root. The embedding model is cached in /home/app/.cache (a volume in compose).
USER app
EXPOSE 8000
ENTRYPOINT ["/app/docker/entrypoint.sh"]
