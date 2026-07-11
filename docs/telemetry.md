# Telemetry (OpenTelemetry)

The `telemetry/` package wires **traces, metrics, and logs** through OpenTelemetry,
and the local stack ships a **reports** backend (Grafana) to view them.

Everything is a **no-op unless `OTEL_ENABLE=true`** — the app runs identically
with telemetry off (that's the default outside docker-compose).

## What's instrumented

| Signal  | Source                                                              |
|---------|---------------------------------------------------------------------|
| Traces  | Django/ASGI requests, psycopg (SQL), redis, httpx (JWKS calls)      |
| Metrics | HTTP server duration/active requests (Django instr.) + `get_meter()` for custom app metrics |
| Logs    | Every stdlib log record (incl. the JSON request log), bridged via a root `LoggingHandler` and **correlated with traces** (`otelTraceID`/`otelSpanID` injected into records) |

`setup_telemetry()` is called at process start by `config/asgi.py` and
`config/awslambda.py`, *before* Django is created, so instrumentation can patch
the request path.

## Reports (Grafana LGTM)

`task docker:up` includes **`grafana/otel-lgtm`** — an all-in-one backend:
OTLP receiver → Tempo (traces) + Prometheus (metrics) + Loki (logs) + Grafana.

- **Grafana UI**: http://localhost:3001 (anonymous admin)
- OTLP HTTP receiver: `lgtm:4318` in-network, `localhost:4319` from the host

The compose `.env` sets `OTEL_ENABLE=true` and points the app at `lgtm:4318`,
so telemetry flows as soon as the stack is up. Explore: **Drilldown → Traces /
Logs / Metrics**, or query Tempo/Loki/Prometheus datasources directly.

## Configuration

| Env var                       | Default                 | Notes                          |
|-------------------------------|-------------------------|--------------------------------|
| `OTEL_ENABLE`                 | `false` (`true` in compose) | Master switch              |
| `OTEL_SERVICE_NAME`           | `cj-django-api`         | `service.name` resource attr   |
| `OTEL_ENVIRONMENT`            | `local`                 | `deployment.environment` attr  |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4319` | `http://lgtm:4318` in compose  |
| `OTEL_EXPORTER`               | `otlp`                  | `console` prints to stdout (debugging) |

## Custom metrics

```python
from telemetry.metrics import get_meter

meter = get_meter("apps.users")
logins = meter.create_counter("users.logins")
logins.add(1, {"method": "keycloak"})
```

## Serverless notes

The Lambda image includes the OTel SDK; set `OTEL_ENABLE=true` +
`OTEL_EXPORTER_OTLP_ENDPOINT` on the functions to export from AWS (e.g. to an
in-VPC collector or a vendor endpoint). Batch exporters flush on a background
thread — for spiky Lambda workloads consider an OTel collector Lambda layer or
extension so spans aren't lost on freeze.
