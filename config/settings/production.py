"""Production settings — secure defaults, no dev bypass."""

from .base import *  # noqa: F403
from .base import KEYCLOAK, env

DEBUG = False
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")

KEYCLOAK["DEV_BYPASS"] = False

# Security hardening.
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
