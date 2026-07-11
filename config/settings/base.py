"""Base settings shared across every environment.

Values are read from the environment (``.env`` via ``django-environ``) so the
same image runs in local/CI/prod by swapping env vars only.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
)
# Load a local .env if present (no-op in containers that inject real env vars).
environ.Env.read_env(BASE_DIR / ".env")

# --------------------------------------------------------------------------- #
# Core
# --------------------------------------------------------------------------- #
SECRET_KEY = env("DJANGO_SECRET_KEY", default="insecure-dev-key-change-me")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# The Django admin is optional: the API is a stateless bearer-token service, so
# sessions/CSRF/messages exist only for the admin. Setting ADMIN_ENABLED=false
# (e.g. on Lambda) drops the admin and all of its supporting apps + middleware.
ADMIN_ENABLED = env.bool("ADMIN_ENABLED", default=True)

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "adrf",
    "corsheaders",
    "drf_spectacular",
    # Local
    "apps.common",
    "apps.users",
]

MIDDLEWARE = [
    "apps.common.logging.RequestLogMiddleware",
    "apps.common.middleware.ContentSizeLimitMiddleware",
    "apps.common.middleware.RateLimitMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # Serves collected static files (admin) under ASGI/uvicorn/Lambda.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # must run before CommonMiddleware
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if ADMIN_ENABLED:
    INSTALLED_APPS = [
        "django.contrib.admin",
        *INSTALLED_APPS[:2],
        "django.contrib.sessions",
        "django.contrib.messages",
        *INSTALLED_APPS[2:],
    ]
    # Admin-only middleware, inserted after CommonMiddleware in request order.
    _common = MIDDLEWARE.index("django.middleware.common.CommonMiddleware")
    MIDDLEWARE[_common + 1 : _common + 1] = [
        "django.middleware.csrf.CsrfViewMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
        "django.contrib.messages.middleware.MessageMiddleware",
    ]
    MIDDLEWARE.insert(_common, "django.contrib.sessions.middleware.SessionMiddleware")

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                # auth/messages processors need the admin-only middleware.
                *(
                    [
                        "django.contrib.auth.context_processors.auth",
                        "django.contrib.messages.context_processors.messages",
                    ]
                    if ADMIN_ENABLED
                    else []
                ),
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# --------------------------------------------------------------------------- #
# Persistence (PostgreSQL via psycopg3 — async-capable)
# --------------------------------------------------------------------------- #
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", default="cj_django"),
        "USER": env("DB_USER", default="cj_django"),
        "PASSWORD": env("DB_PASSWORD", default="cj_django"),
        "HOST": env("DB_HOST", default="localhost"),
        "PORT": env.int("DB_PORT", default=5432),
        "CONN_MAX_AGE": env.int("DB_CONN_MAX_AGE", default=0),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "users.User"

# --------------------------------------------------------------------------- #
# Cache (Redis)
# --------------------------------------------------------------------------- #
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CACHE_ENABLE = env.bool("CACHE_ENABLE", default=True)
CACHE_NAMESPACES = tuple(env.list("CACHE_NAMESPACES", default=["users", "auth"]))

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}

# --------------------------------------------------------------------------- #
# Edge middleware (content-size guard + rate limiting)
# --------------------------------------------------------------------------- #
MAX_REQUEST_BODY_SIZE = env.int("MAX_REQUEST_BODY_SIZE", default=2 * 1024 * 1024)  # 2 MB
RATE_LIMIT = {
    "ENABLE": env.bool("RATE_LIMIT_ENABLE", default=True),
    "REQUESTS": env.int("RATE_LIMIT_REQUESTS", default=100),
    "WINDOW_SECONDS": env.int("RATE_LIMIT_WINDOW_SECONDS", default=60),
}

# --------------------------------------------------------------------------- #
# Keycloak (OIDC bearer-token auth + RBAC)
# --------------------------------------------------------------------------- #
KEYCLOAK = {
    "SERVER_URL": env("KEYCLOAK_SERVER_URL", default="http://localhost:8080"),
    "REALM": env("KEYCLOAK_REALM", default="cj-realm"),
    "CLIENT_ID": env("KEYCLOAK_CLIENT_ID", default="cj-django-api"),
    "JWKS_TTL": env.int("KEYCLOAK_JWKS_TTL", default=3600),
    # When True (dev/test only) the X-Dev-Sub / X-Dev-Roles headers bypass JWT verification.
    "DEV_BYPASS": env.bool("KEYCLOAK_DEV_BYPASS", default=False),
}

# --------------------------------------------------------------------------- #
# CORS (browser frontends)
# --------------------------------------------------------------------------- #
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_CREDENTIALS = env.bool("CORS_ALLOW_CREDENTIALS", default=False)

# --------------------------------------------------------------------------- #
# DRF + OpenAPI
# --------------------------------------------------------------------------- #
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.users.auth.keycloak.KeycloakAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "EXCEPTION_HANDLER": "apps.common.exceptions.custom_exception_handler",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "CJ Django MVC API",
    "DESCRIPTION": "Async Django modular-monolith — Keycloak RBAC, Redis cache.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # Bearer tokens come from Keycloak (OIDC).
    "SECURITY": [{"bearerAuth": []}],
    "COMPONENTS": {
        "securitySchemes": {
            "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
        }
    },
}

# --------------------------------------------------------------------------- #
# Passwords / i18n / static
# --------------------------------------------------------------------------- #
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise serves the collected files (hashed + compressed) in prod images;
# local/test override to finder-based serving so no collectstatic is needed.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# --------------------------------------------------------------------------- #
# Logging (structured JSON)
# --------------------------------------------------------------------------- #
LOG_LEVEL = env("LOG_LEVEL", default="INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {"()": "apps.common.logging.JsonFormatter"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "json"},
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
