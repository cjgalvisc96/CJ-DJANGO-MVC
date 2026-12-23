# CJ-DJANGO-MVC

An **async** Django modular monolith following the
[HackSoft Django-Styleguide](https://github.com/HackSoftware/Django-Styleguide): business logic in
`services/` (writes) and `selectors/` (reads), thin `adrf` APIs, and boundaries enforced by
import-linter. It ships with Keycloak RBAC, a Redis cache, OpenTelemetry, and a serverless AWS
deployment (Terraform + Terragrunt).

## Features

- **Async end-to-end** — Django 6 + DRF via `adrf`, served over ASGI (uvicorn); async ORM
  (`aget`/`acreate`/`asave`), async Redis, async JWKS fetch.
- **Auth & RBAC** — Keycloak OIDC bearer tokens (RS256, JWKS cached and refreshed on key rotation);
  realm roles `admin` / `member` gated with `HasRole` / `HasAnyRole`; users synced from the token.
- **Redis cache** — namespace-aware async wrapper + read-through `cached()` that fails open.
- **Edge middleware** — Redis fixed-window rate limit (fails open), request-size guard, JSON
  request logs with request ids, `/health/` (DB + Redis).
- **OpenAPI** — Swagger UI at `/api/docs/` (drf-spectacular); optional Django admin.
- **OpenTelemetry** — traces, metrics, and logs (`telemetry/`, `OTEL_ENABLE`-gated) exported to a
  Grafana LGTM container.
- **Serverless AWS** — Lambda (Mangum) + API Gateway, Aurora Serverless v2, ElastiCache
  Serverless, all via Terraform modules + Terragrunt (`local` env runs against the floci emulator).

## Architecture

Flat Styleguide layout per app; `apps/common` is the only shared kernel.

```
apps/<app>/
  models.py     # data + constraints only
  services/     # WRITE side — async, keyword-only functions (package, re-exported in __init__)
  selectors/    # READ side — async queries, never write
  apis.py       # thin adrf views: validate → call service/selector → serialize
  urls.py  tests/
```

import-linter (`task check:architecture`) enforces: feature apps are independent, models don't
import services/apis, selectors don't import services. Details in
[docs/architecture.md](docs/architecture.md).

## Quick start

```bash
task env:create        # uv sync + copy .env.example → .env
task docker:up         # postgres + redis + keycloak + app + grafana lgtm (migrates & seeds)
curl localhost:8001/health/
```

| Service | URL |
|---------|-----|
| API · Swagger · admin | http://localhost:8001 (`/api/docs/`, `/admin/`, `/health/`) |
| Keycloak | http://localhost:8081 (admin / admin) |
| Grafana | http://localhost:3001 |

Ports are non-default to coexist with other local stacks; override them in `.env`. `task run`
starts uvicorn on the host instead (point `.env` hosts at `localhost` first). The admin needs a
superuser (`manage.py createsuperuser`); seeded users have no usable password.

## Using the API

| Endpoint | Access |
|----------|--------|
| `GET /api/v1/users/me/` | any authenticated user |
| `GET /api/v1/users/?search=&role=&limit=&offset=` | `admin` |
| `GET /api/v1/users/<uuid>/` | `admin` (Redis-cached) |

**Dev bypass** — the compose app runs `config.settings.local`, which accepts `X-Dev-Sub` /
`X-Dev-Roles` headers instead of a JWT (never in production settings):

```bash
curl -H "X-Dev-Sub: dev-member" -H "X-Dev-Roles: member" localhost:8001/api/v1/users/me/   # 200
curl -H "X-Dev-Sub: dev-member" -H "X-Dev-Roles: member" localhost:8001/api/v1/users/      # 403
curl -H "X-Dev-Sub: dev-admin"  -H "X-Dev-Roles: admin"  localhost:8001/api/v1/users/      # 200
```

### Exercise auth & RBAC

```bash
# Grab tokens (Keycloak seeded with admin@example.com / member@example.com)
ADMIN=$(task kc:token -- admin@example.com admin)
MEMBER=$(task kc:token -- member@example.com member)

curl -H "Authorization: Bearer $MEMBER" localhost:8001/api/v1/users/me/     # 200
curl -H "Authorization: Bearer $MEMBER" localhost:8001/api/v1/users/        # 403 (admin only)
curl -H "Authorization: Bearer $ADMIN"  localhost:8001/api/v1/users/        # 200
```

> **Known issue:** `task kc:token` mints tokens via `http://localhost:8081`, so their issuer is
> `http://localhost:8081/realms/cj-realm`, while the containerized app validates against
> `KEYCLOAK_SERVER_URL=http://keycloak:8080`. With the default `.env` these calls currently return
> **401 "Invalid issuer"**; use the dev-bypass headers above until the issuer is aligned.

## Screenshots

| Swagger UI | RBAC: member gets 403 on an admin-only route |
|---|---|
| ![Swagger UI](docs/assets/screenshots/01-swagger-overview.png) | ![403 for member](docs/assets/screenshots/03-member-list-users-403.png) |
| **Django admin (Keycloak-synced users)** | **Grafana: traces** |
| ![Django admin](docs/assets/screenshots/07-django-admin-users.png) | ![Grafana traces](docs/assets/screenshots/09-grafana-traces.png) |

More in [docs/screenshots.md](docs/screenshots.md).

## Quality gates

The same Taskfile targets run locally and in CI (`.github/workflows/ci.yml`):

```bash
task check:all       # ruff (lint + format) + mypy (django-stubs) + import-linter + bandit
task test:coverage   # pytest, parallel + randomized, coverage ≥97%
task trivy           # dependency CVEs + secrets + Dockerfile misconfig
```

`task test` needs no services (in-memory SQLite, dev-bypass auth); CI runs the suite against
Postgres + Redis. Infra changes are checked by `.github/workflows/cd.yml`
(`task terragrunt:trivy` + terragrunt plan); see [docs/cicd.md](docs/cicd.md).

## Docs

```bash
task docs:serve    # MkDocs site at http://localhost:8003
task docs:build    # strict build
```

Covers getting started, architecture, auth & RBAC, caching, middleware, testing, telemetry,
infrastructure ([infra/README.md](infra/README.md)), and CI/CD.

## AI harness (Claude Code + agents)

- [`AGENTS.md`](AGENTS.md) — entry point: golden rules, commands, gotchas (`CLAUDE.md` links to it).
- [`.harness/`](.harness/README.md) — all agent guidance, for any model or tool; `.claude/` only
  links here. Always-on rules (architecture, coding style, testing), skills
  (`add-endpoint`, `add-app`), and the `/quality-gate` command that mirrors CI.
- [`.harness/<role>/role.md`](.harness/README.md) — role charters (Lead, Developer, Architect, Tester, DevOps,
  SRE) with responsibilities, boundaries, and hand-offs.

## Layout

```
apps/common/   shared kernel: BaseModel, cache, middleware, exceptions, logging, health, pagination
apps/users/    Keycloak auth (auth/) + RBAC, User model, services/ selectors/ apis
config/        settings/{base,local,production,test}, urls, asgi/wsgi, awslambda (Mangum handlers)
telemetry/     OpenTelemetry setup (traces, metrics, logs)
docker/        Keycloak realm export (seeded users/roles)
infra/         terraform/modules + terragrunt (_envcommon + live/{local,dev,prod})
docs/          MkDocs site
```

## Requirements

Python 3.15+, Docker, [uv](https://docs.astral.sh/uv/),
[go-task](https://taskfile.dev/). For infra work: Terraform, Terragrunt, Trivy (and Infracost
optionally).
