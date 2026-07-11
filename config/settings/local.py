"""Local development settings."""

from .base import *  # noqa: F403
from .base import KEYCLOAK

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Any origin may call the API locally (browser frontends on arbitrary dev ports).
CORS_ALLOW_ALL_ORIGINS = True

# Serve static straight from the app finders — no collectstatic in dev.
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Allow the X-Dev-Sub / X-Dev-Roles header bypass locally so the API can be
# exercised without a live Keycloak token.
KEYCLOAK["DEV_BYPASS"] = True
