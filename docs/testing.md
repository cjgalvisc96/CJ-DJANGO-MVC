# Testing

```bash
task test            # parallel + randomized
task test:coverage   # enforce ≥97% coverage
```

## Conventions

- Tests live in each app's `tests/` package, split by concern:
  `test_services.py`, `test_selectors.py`, `test_apis.py`, `test_auth*.py`,
  `test_models.py`, `test_middleware.py`, etc.
- `factory_boy` factories in `apps/users/tests/factories.py`.
- Async tests run under `pytest-asyncio` (`asyncio_mode = "auto"`).
- DB-touching async tests use `@pytest.mark.django_db(transaction=True)`.

## Parallel + randomized

`addopts = "-q --strict-markers -n auto --dist loadscope"`:

- **pytest-xdist** (`-n auto`) runs tests across all cores; `--dist loadscope`
  keeps each module on one worker (each xdist worker gets its own test DB).
- **pytest-randomly** randomizes order every run to surface inter-test coupling.

## Coverage

The gate is **≥97%** (`fail_under = 97`), enforced by `task test:coverage` and
in CI. Migrations, tests, and management commands are excluded from the source
measured.

## What's covered

- **Auth**: full RS256 verify against a locally generated key + JWKS, claim
  extraction, audience/issuer checks, dev bypass, token-parsing edge cases, and
  key rotation.
- **RBAC**: `HasRole` / `HasAnyRole`, plus API-level 200/403 checks.
- **Services/selectors**: create/update/sync + filtered/paginated reads.
- **Middleware, cache, exceptions, logging, health**: unit-tested with fakes.
