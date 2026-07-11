"""Local development settings."""

from .base import *  # noqa: F403
from .base import KEYCLOAK

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Allow the X-Dev-Sub / X-Dev-Roles header bypass locally so the API can be
# exercised without a live Keycloak token.
KEYCLOAK["DEV_BYPASS"] = True
