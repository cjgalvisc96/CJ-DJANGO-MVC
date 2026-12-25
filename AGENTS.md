# CJ-DJANGO-MVC — instructions for AI agents

Async Django modular-monolith (HackSoft Django-Styleguide) with Keycloak RBAC,
Redis cache, and a serverless AWS deployment.

## Golden rules

- **Async everywhere.** No sync ORM in the request path — use `aget`/`acreate`/
  `asave`/`async for`; wrap sync-only APIs (`full_clean`) in `sync_to_async`.
- **Logic lives in `services/` (writes) and `selectors/` (reads)** — both are
  directory packages re-exporting from `__init__.py`. Views are thin.
- **Respect the boundaries** (import-linter): feature apps are independent,
  `apps.common` is the only shared kernel, models don't import services/apis,
  selectors don't import services.
- Roles come from the **verified Keycloak token** (`request.auth`), gated by
  `HasRole` / `HasAnyRole`.

## Harness

All guidance for agents lives in [`.harness/`](.harness/README.md) and applies to any model or tool:

- **Rules (always apply):** [`architecture`](.harness/rules/architecture.md),
  [`coding style`](.harness/rules/coding-style.md), [`testing`](.harness/rules/testing.md),
  [`operations`](.harness/rules/operations.md).
- **Procedures:** [`add a feature app`](.harness/skills/add-app/SKILL.md),
  [`add an endpoint`](.harness/skills/add-endpoint/SKILL.md).
- **Specialists:** [`architect`](.harness/agents/architect.md) reviews structural changes,
  [`tester`](.harness/agents/tester.md) finds and writes missing tests.
- **Before finishing any change:** run `task check:all`
  ([`quality gate`](.harness/commands/quality-gate.md)).
- Roles: `.harness/<role>/role.md` (lead, developer, architect, tester, devops, sre) —
  see `.harness/README.md`.

## Commands (Taskfile)

```bash
task docker:up          # postgres + redis + keycloak + app + grafana lgtm
task run                # uvicorn (host)
task check:all          # every gate: ruff, mypy, migrations, bandit, tests + coverage, import-linter
task test:coverage      # pytest (parallel+random), ≥97%
task check:security     # trivy: CVEs, secrets, Dockerfile
task terragrunt:plan ENV=local   # infra vs floci (task floci:up first)
```

## Layout

```
apps/common/   shared kernel (BaseModel, cache, middleware, exceptions, logging, health)
apps/users/    Keycloak auth + RBAC, User, services/ selectors/ apis
config/        settings/{base,local,production,test}, asgi/wsgi, urls
infra/         terraform modules + terragrunt (_envcommon + live/{local,dev,prod})
docs/          mkdocs site
```

## Gotchas

- DRF calls auth synchronously; `adrf` runs it in a `sync_to_async` thread, so the
  Keycloak authenticator is a sync shell driving async work via `async_to_sync`.
- Keycloak's `sub` claim lives in the **`basic`** client scope — keep it in the
  realm client's `defaultClientScopes`.
- `.env` holds the compose service hostnames; `test` settings pin DB to localhost.
