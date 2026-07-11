"""Test settings — fast, isolated, dev-bypass auth enabled."""

import secrets

from .base import *  # noqa: F403
from .base import DATABASES, KEYCLOAK, RATE_LIMIT, env

DEBUG = False
# Generated per run — no hardcoded secret. Tests never persist across processes.
SECRET_KEY = secrets.token_urlsafe(50)

# By default tests run against an in-memory SQLite database so they need **no
# external services** (no Docker/Postgres) — handy when other projects are using
# the local Postgres port. Django's async ORM works over SQLite (thread-pooled).
# Set USE_POSTGRES_TEST=1 to run against the real Postgres instead (CI does this,
# to catch Postgres-specific behavior since the app deploys on Aurora Postgres).
if env.bool("USE_POSTGRES_TEST", default=False):
    # Tests run on the host / CI runner: reach Postgres on localhost at its
    # published port (POSTGRES_PORT=5433 locally to avoid clashes; 5432 in CI).
    DATABASES["default"]["HOST"] = "localhost"
    DATABASES["default"]["PORT"] = env.int("POSTGRES_PORT", default=5432)
else:
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }

# Tests exercise auth via the header bypass instead of standing up Keycloak.
# Pin Keycloak settings so token-verification tests are deterministic regardless
# of the (compose-oriented) .env values.
KEYCLOAK["DEV_BYPASS"] = True
KEYCLOAK["SERVER_URL"] = "http://localhost:8080"
KEYCLOAK["REALM"] = "cj-realm"
KEYCLOAK["CLIENT_ID"] = "cj-django-api"

# Disable rate limiting globally in tests (the middleware is covered by its own
# unit tests with a fake Redis); keeps API tests from depending on a live Redis.
RATE_LIMIT["ENABLE"] = False

# Speed up password hashing in tests.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Finder-based static serving — no collectstatic/manifest required in tests.
# Autorefresh also skips the startup STATIC_ROOT scan (dir doesn't exist here).
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Use the local-memory cache in tests so no Redis server is required for the
# framework cache; the async RedisCache wrapper is unit-tested against fakes.
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
}

# Disable the app-level Redis cache: get_cache() becomes a no-op wrapper (reads
# miss, writes/invalidations skip), so cached endpoints behave as pass-through
# without a Redis server. Caching behavior itself is unit-tested with fakes.
CACHE_ENABLE = False
