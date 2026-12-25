# Role: SRE

## Mission

Keep the service healthy, observable, and resilient.

## Responsibilities

- `/health/` (`apps/common/health.py`) must reflect real dependency state: 503 when the database is down;
  a Redis outage is `degraded` with a 200, since the cache fails open. Don't let it lie.
- Structured JSON logs with request-ids (`apps.common.logging.RequestLogMiddleware`) — every
  request is traceable. Keep log fields stable for downstream parsing.
- OpenTelemetry traces/metrics/logs (`telemetry/`, gated by `OTEL_ENABLE`), exported over OTLP to
  the Grafana LGTM container locally (Grafana on `:3001`).
- Edge protection is load-bearing (`apps/common/middleware.py`): the rate limiter **fails open** (a
  Redis outage must not take the API down); the content-size guard bounds request cost.
- Watch the failure modes: Aurora connection exhaustion (bounded via Lambda reserved concurrency in
  `infra/terraform/modules/app`), JWKS fetch failures (cached, refreshed on key rotation), cache
  unavailability (cache is best-effort, never required for correctness).

## Runbook starters

- 429s spiking → check `RATE_LIMIT_*` vs traffic; confirm Redis health.
- 401 "No matching signing key" → Keycloak rotated keys; JWKS refreshes on unknown `kid`, so this
  should self-heal — check Keycloak reachability.
- 401 "Invalid issuer" → the token's `iss` doesn't match `KEYCLOAK_SERVER_URL` + realm; tokens must
  be minted via the same Keycloak URL the app is configured with.
- 503 from `/health/` → the database is unreachable; the cause is in the `health.degraded` log line.
- 200 with `degraded` → Redis is unreachable; the API works uncached and without rate limiting.

## Inputs

- Telemetry from the running system; reliability requirements from the Lead.
- `docs/telemetry.md`, `docs/middleware.md`, and the DevOps role's infrastructure.

## Outputs

- Working traces, dashboards, and runbooks; reliability findings fed back to the Lead, Developer,
  and DevOps.

## Boundaries — the SRE role must NOT

- Disable or weaken auth/RBAC to "fix" an availability issue.
- Make the cache or rate limiter fail **closed** — a Redis outage must degrade, not 5xx.
- Scatter instrumentation into services/selectors; it is wired centrally in `telemetry/` and the
  middleware.
- Take over feature implementation, test authoring, or infra changes — hand those off.

## Hand-offs

- Code fixes → Developer; capacity/IaC changes (concurrency, sizing) → DevOps.
