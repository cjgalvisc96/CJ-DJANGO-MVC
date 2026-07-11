"""AWS Lambda entrypoints (container image handlers).

Two handlers share the same image:

- ``api``     — the ASGI app behind API Gateway, adapted by Mangum.
- ``migrate`` — a one-off invocation that applies Django migrations.

The Lambda function's ``image_config.command`` selects which handler runs, so a
single image serves both the API function and the migration function.
"""

import os
from typing import Any

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

from telemetry import setup_telemetry

# Before Django starts, so instrumentation patches the request path
# (no-op unless OTEL_ENABLE=true).
setup_telemetry()


def _handler() -> Any:  # lazy so Django is configured once per cold start
    from mangum import Mangum

    from config.asgi import application

    # Django's ASGIHandler and Mangum's ASGIApp protocol differ only in dict vs
    # MutableMapping variance — compatible at runtime.
    return Mangum(application, lifespan="off")  # type: ignore[arg-type]


# API Gateway (HTTP API, payload format 2.0) -> ASGI.
api = _handler()


def migrate(event: dict[str, Any] | None = None, context: object = None) -> dict[str, Any]:
    """Apply Django migrations. Invoke once per deploy (e.g. `aws lambda invoke`)."""
    import django

    django.setup()
    from io import StringIO

    from django.core.management import call_command

    out = StringIO()
    call_command("migrate", "--noinput", stdout=out, stderr=out)
    return {"statusCode": 200, "body": out.getvalue()}
