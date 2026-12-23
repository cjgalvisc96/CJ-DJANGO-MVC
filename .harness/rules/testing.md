# Rule: Testing

- Tests live in each app's `tests/` package, named `test_*.py`.
- Coverage gate is **≥97%** (`fail_under = 97`, branch coverage over `apps/`). Never lower it,
  widen `[tool.coverage.run] omit`, or sprinkle `# pragma: no cover` to pass.
- Tests must be **order-independent** (pytest-randomly) and **parallel-safe**
  (pytest-xdist, per-worker DBs) — no shared mutable state between tests.

## Environments

- Local default: `config.settings.test` uses **in-memory SQLite**, locmem cache, `CACHE_ENABLE=False`,
  rate limiting off, and dev-bypass auth — no Docker/Keycloak/Redis needed.
- CI runs the same suite against **real Postgres + Redis** (`USE_POSTGRES_TEST=1`), so avoid
  SQLite-only behavior. Reproduce locally with `USE_POSTGRES_TEST=1 POSTGRES_PORT=5433 task test`
  while the compose stack is up.
- Tests never call live Keycloak or the network: API tests authenticate with the `X-Dev-Sub` /
  `X-Dev-Roles` headers; JWT tests sign tokens with a locally generated RSA key and fake JWKS.

## Async + DB

- Async tests run under `pytest-asyncio` (`asyncio_mode = "auto"`).
- DB-touching async tests: `@pytest.mark.django_db(transaction=True)`.
- Prefer in-memory fakes for pure logic (cache, middleware, JWKS, permissions);
  only hit the DB when the behavior under test needs it.

## Must-cover branches

- Token verification: valid, bad issuer, bad audience, malformed, missing `sub`,
  key rotation (JWKS refresh on unknown `kid`).
- RBAC: allowed (200) and denied (403) per gated endpoint.
- Middleware: rate-limit block (429), fail-open on Redis error, size guard (413).

## When adding code

- Tests ship in the same change as the code (services, selectors, apis — happy, edge, error).
- Defects found by tests go back to the Developer; don't bend a test around a bug.

Run: `task test` (fast) / `task test:coverage` (enforce gate).
