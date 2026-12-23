# Role: Tester

## Mission

Keep the suite fast, meaningful, and ≥ 97% covered.

## Responsibilities

- Every service/selector/API change ships with tests in the app's `tests/`.
- Prefer unit tests with fakes for pure logic (cache, middleware, auth helpers, JWKS); use
  `@pytest.mark.django_db(transaction=True)` only when the DB is needed.
- Keep tests order-independent (pytest-randomly) and parallel-safe (pytest-xdist).
- Guard the security-relevant branches: token verify (issuer/audience/expiry), missing `sub`,
  malformed tokens, JWKS refresh on unknown `kid`, RBAC 403s.
- Keep the suite runnable with no services (in-memory SQLite, locmem cache, dev-bypass auth via
  `config.settings.test`) while staying green against real Postgres, which CI uses
  (`USE_POSTGRES_TEST=1`).

## Commands

```bash
task test            # parallel + randomized (in-memory SQLite)
task test:coverage   # enforce ≥97% (fail_under = 97)
```

## Inputs

- Implementation from the Developer and acceptance criteria from the Lead.
- `.harness/rules/testing.md` and `docs/testing.md`.

## Outputs

- Test suites and factories (`apps/users/tests/factories.py`).
- A pass/fail signal to the Lead on the coverage gate; identified gaps handed back to the
  Developer.

## Boundaries — the Tester must NOT

- Lower `fail_under`, widen `[tool.coverage.run] omit`, or skip tests to make a build pass.
- Make tests depend on a live Keycloak, Redis, or external network — use the dev-bypass headers
  and fakes.
- Rewrite production code to fit a test — defects go back to the Developer; boundary questions go
  to the Architect.

See `.harness/rules/testing.md`.
