# syntax=docker/dockerfile:1.7
# Verita API for a Render free web service (render.yaml): one container, 512 MB, no persistent
# disk. Build from the repository root:
#   docker build -f deploy/render/Dockerfile .
# The HI-Small demo pack (deploy/render/demo-pack) is verified and loaded into SQLite at BUILD
# time (about 2 minutes), so a cold start only seeds the demo users. The disk is wiped on every
# restart: demo cases, users and the signing key start fresh each time.

FROM python:3.11-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.28 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN uv sync --frozen --no-install-project --no-dev
COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY backend/verita ./verita
RUN uv sync --frozen --no-dev
COPY configs /srv/verita/configs
COPY prompts /srv/verita/prompts
COPY reports /srv/verita/reports
COPY deploy/render/demo-pack /srv/verita/demo-pack
ENV VERITA_ENV=dev \
    VERITA_REPO_ROOT=/srv/verita \
    VERITA_DATA_ROOT=/srv/verita \
    VERITA_DATASET=hi_small \
    VERITA_DEMO_PACK=/srv/verita/demo-pack \
    VERITA_DATABASE_URL=sqlite+pysqlite:////srv/verita/state/verita.sqlite
RUN mkdir -p /srv/verita/state \
    && /app/.venv/bin/verita db upgrade \
    && /app/.venv/bin/verita demo load --pack /srv/verita/demo-pack

FROM python:3.11-slim AS runtime
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y pip setuptools wheel \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin verita
WORKDIR /app
COPY --from=build --chown=10001:10001 /app /app
COPY --from=build --chown=10001:10001 /srv/verita /srv/verita
# VERITA_ENV=dev because prod requires PostgreSQL; Render terminates HTTPS in front of it.
ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VERITA_ENV=dev \
    VERITA_REPO_ROOT=/srv/verita \
    VERITA_DATA_ROOT=/srv/verita \
    VERITA_DATASET=hi_small \
    VERITA_DEMO_PACK=/srv/verita/demo-pack \
    VERITA_DATABASE_URL=sqlite+pysqlite:////srv/verita/state/verita.sqlite \
    VERITA_SIGNING_KEY_PATH=/srv/verita/state/keys/verita-signing.pem \
    VERITA_PUBLIC_KEY_PATH=/srv/verita/state/keys/verita-pub.pem \
    VERITA_LLM_PROVIDERS=[]
USER 10001
EXPOSE 10000
# One worker keeps the API near 390 MB at peak (measured with this pack); Render sets $PORT.
CMD ["sh", "-c", "verita users seed-demo && exec uvicorn verita.api.app:create_app --factory --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --proxy-headers --forwarded-allow-ips '*'"]
