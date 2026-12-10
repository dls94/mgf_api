# Image de production de l'API Magnify Music.
# Image complète pour la construction : elle contient déjà git, nécessaire
# car mgf-core est une dépendance git (voir pyproject.toml).
FROM python:3.13-bookworm AS build

RUN pip install --no-cache-dir uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .


FROM python:3.13-slim-bookworm

RUN useradd --system --uid 1000 --home /app magnify
WORKDIR /app
COPY --from=build --chown=magnify:magnify /app /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src:/app" \
    PYTHONUNBUFFERED=1

USER magnify
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')"

# Applique les migrations puis démarre l'API.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn magnify_api.main:app --host 0.0.0.0 --port 8000 --workers ${API_WORKERS:-2} --proxy-headers --forwarded-allow-ips='*'"]
