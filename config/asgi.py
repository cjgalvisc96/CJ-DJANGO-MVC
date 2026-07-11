"""ASGI entrypoint — the primary (async) interface for this project."""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

from telemetry import setup_telemetry

# Must run before the Django application is created so the OpenTelemetry
# instrumentation can patch the request path (no-op unless OTEL_ENABLE=true).
setup_telemetry()

from django.core.asgi import get_asgi_application  # noqa: E402

application = get_asgi_application()
