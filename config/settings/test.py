"""Test settings — fast, isolated, dev-bypass auth enabled."""

import secrets

from .base import *  # noqa: F403
from .base import DATABASES, KEYCLOAK, RATE_LIMIT

DEBUG = False
# Generated per run — no hardcoded secret. Tests never persist across processes.
SECRET_KEY = secrets.token_urlsafe(50)

# Tests run on the host (CI service containers / local docker-compose port maps),
# where Postgres is on localhost — regardless of the compose-oriented .env host.
DATABASES["default"]["HOST"] = "localhost"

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

# Use the local-memory cache in tests so no Redis server is required for the
# framework cache; the async RedisCache wrapper is unit-tested against fakes.
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
}
