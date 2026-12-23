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

- Rules (always on): `.harness/rules/{architecture,coding-style,testing}.md`.
- Skills (procedures): `.harness/skills/add-endpoint/`, `.harness/skills/add-app/`.
- Pre-merge gate (mirrors CI): `/quality-gate` → `.harness/commands/quality-gate.md`.
- Roles: `.harness/<role>/role.md` (lead, developer, architect, tester, devops, sre) —
  see `.harness/README.md`.

## Commands (Taskfile)

```bash
task docker:up          # postgres + redis + keycloak + app + grafana lgtm
task run                # uvicorn (host)
task check:all          # ruff + mypy + import-linter + bandit
task test:coverage      # pytest (parallel+random), ≥97%
task trivy              # security scan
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
