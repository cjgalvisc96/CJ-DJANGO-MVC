# syntax=docker/dockerfile:1

# --------------------------------------------------------------------------- #
# base — Python + uv
# --------------------------------------------------------------------------- #
FROM python:3.15.0-slim AS base
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/
WORKDIR /app

# --------------------------------------------------------------------------- #
# builder — resolve + install deps (cached on the lockfile)
# --------------------------------------------------------------------------- #
FROM base AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-default-groups
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-default-groups

# --------------------------------------------------------------------------- #
# dev — reload server, includes dev+test groups
# --------------------------------------------------------------------------- #
FROM base AS dev
ENV DJANGO_SETTINGS_MODULE=config.settings.local
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project
COPY . /app
RUN uv sync --frozen
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health/').status==200 else 1)"
CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# --------------------------------------------------------------------------- #
# prod — lean, non-root, gunicorn + uvicorn workers
# --------------------------------------------------------------------------- #
FROM base AS prod
ENV DJANGO_SETTINGS_MODULE=config.settings.production
# Security fixes newer than the base image; pip is not needed at runtime (and bundles its own deps).
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall --yes --root-user-action=ignore pip
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app
# Bake the hashed/compressed static files (admin) for WhiteNoise to serve.
RUN ALLOWED_HOSTS=localhost DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput
RUN adduser --disabled-password --gecos "" --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health/').status==200 else 1)"
CMD ["gunicorn", "config.asgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "3"]

# --------------------------------------------------------------------------- #
# lambda — AWS Lambda container image. One image, two handlers:
#   config.awslambda.api      -> ASGI API behind API Gateway (via Mangum)
#   config.awslambda.migrate  -> one-off `manage.py migrate`
# The Lambda function's image command selects the handler.
# --------------------------------------------------------------------------- #
FROM public.ecr.aws/lambda/python:3.15 AS lambda
ENV DJANGO_SETTINGS_MODULE=config.settings.production
WORKDIR ${LAMBDA_TASK_ROOT}
COPY pyproject.toml README.md ./
COPY apps ./apps
COPY config ./config
COPY telemetry ./telemetry
COPY manage.py ./
# Install the project + runtime deps into the Lambda task root.
RUN python -m pip install --no-cache-dir . && python -m pip cache purge || true
# Static files baked in so the admin works if ADMIN_ENABLED=true is set later.
RUN ALLOWED_HOSTS=localhost DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput
CMD ["config.awslambda.api"]

