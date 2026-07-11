# Rule: Testing

- Tests live in each app's `tests/` package, named `test_*.py`.
- Coverage gate is **≥97%** (`fail_under = 97`).
- Tests must be **order-independent** (pytest-randomly) and **parallel-safe**
  (pytest-xdist, per-worker DBs) — no shared mutable state between tests.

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

Run: `task test` (fast) / `task test:coverage` (enforce gate).
