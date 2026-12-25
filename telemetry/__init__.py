"""OpenTelemetry wiring: traces, metrics, and logs.

Everything is a **no-op unless ``OTEL_ENABLE=true``** — the app runs identically
with telemetry off. When enabled, ``setup_telemetry()``:

- builds a shared ``Resource`` (service name/version, environment),
- installs trace / metric / log providers exporting via OTLP (or the console,
  for debugging),
- auto-instruments Django (ASGI), psycopg, redis, and httpx.

Call it once at process start — ``config/asgi.py`` and ``config/awslambda.py``
do — *before* the Django application is created, so instrumentation can patch
the request path. Reads plain env vars (see ``telemetry.config``), not Django
settings, to stay independent of settings load order.

The "reports" side is Grafana: run ``task docker:up`` (grafana/otel-lgtm) and open
the dashboards — traces (Tempo), metrics (Prometheus), logs (Loki) in one place.
"""

import logging

from telemetry.config import TelemetryConfig

logger = logging.getLogger(__name__)

_configured = False


def setup_telemetry() -> bool:
    """Install providers + instrumentation. Returns True when telemetry is active."""
    global _configured
    config = TelemetryConfig.from_env()
    if not config.enabled:
        return False
    if _configured:  # idempotent: uvicorn --reload / repeated imports
        return True

    from telemetry.logs import setup_logs
    from telemetry.metrics import setup_metrics
    from telemetry.traces import setup_traces

    resource = config.resource()
    setup_traces(config, resource)
    setup_metrics(config, resource)
    setup_logs(config, resource)
    _instrument_libraries()

    _configured = True
    logger.info(
        "telemetry enabled",
        extra={"exporter": config.exporter, "endpoint": config.endpoint},
    )
    return True


def _instrument_libraries() -> None:
    """Auto-instrument the request path and outbound clients."""
    from opentelemetry.instrumentation.django import DjangoInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.logging import LoggingInstrumentor
    from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
    from opentelemetry.instrumentation.redis import RedisInstrumentor

    DjangoInstrumentor().instrument(is_sql_commentor_enabled=True)
    PsycopgInstrumentor().instrument()
    RedisInstrumentor().instrument()
    HTTPXClientInstrumentor().instrument()
    # Injects otelTraceID / otelSpanID into log records, which the app's
    # JsonFormatter emits automatically (log <-> trace correlation).
    LoggingInstrumentor().instrument(set_logging_format=False)
