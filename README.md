# CJ-DJANGO-MVC

An **async Django** modular monolith that follows the
[HackSoft Django-Styleguide](https://github.com/HackSoftware/Django-Styleguide), with Keycloak
RBAC, a Redis cache, OpenTelemetry, and a serverless AWS deployment.

![Swagger UI](docs/assets/screenshots/01-swagger-overview.png)

## Quick start

Needs Docker, Python 3.15+, [uv](https://docs.astral.sh/uv/) and [go-task](https://taskfile.dev/).

```bash
task env:create   # install dependencies, copy .env.example → .env
task docker:up    # start everything, migrate and seed
```

| Service | URL | Login |
|---------|-----|-------|
| Swagger UI | http://localhost:8001/api/docs/ | bearer token, see below |
| Django admin | http://localhost:8001/admin/ | create one with `manage.py createsuperuser` |
| Keycloak | http://localhost:8081 | `admin` / `admin` |
| Grafana | http://localhost:3001 | none |

## Try it

Keycloak is seeded with an `admin` and a `member` user:

```bash
ADMIN=$(task kc:token -- admin@example.com admin)
MEMBER=$(task kc:token -- member@example.com member)

curl -H "Authorization: Bearer $MEMBER" localhost:8001/api/v1/users/me/   # 200
curl -H "Authorization: Bearer $MEMBER" localhost:8001/api/v1/users/      # 403, admin only
curl -H "Authorization: Bearer $ADMIN"  localhost:8001/api/v1/users/      # 200
```

| Endpoint | Access |
|----------|--------|
| `GET /api/v1/users/me/` | any authenticated user |
| `GET /api/v1/users/?search=&role=&limit=&offset=` | `admin` |
| `GET /api/v1/users/<uuid>/` | `admin`, cached in Redis |
| `GET /health/` | public, 503 when the database is down |

| `member` is refused | `admin` gets the list |
|---|---|
| ![403 for member](docs/assets/screenshots/03-member-list-users-403.png) | ![200 for admin](docs/assets/screenshots/04-admin-list-users-200.png) |
| **Users synced from Keycloak** | **Every request traced in Grafana** |
| ![Django admin](docs/assets/screenshots/07-django-admin-users.png) | ![Grafana traces](docs/assets/screenshots/09-grafana-traces.png) |

[All screenshots](docs/screenshots.md) come from an end-to-end Playwright run; refresh them with
`task docs:screenshots`.

## How it is organized

```
apps/common/   shared kernel: base model, cache, middleware, errors, logging, health
apps/users/    Keycloak auth + RBAC, users
config/        settings, urls, ASGI and Lambda entrypoints
telemetry/     OpenTelemetry traces, metrics and logs
infra/         Terraform modules + Terragrunt environments
e2e/           Playwright walkthrough
```

Every app has the same layers, and import-linter enforces the boundaries between them:

```
models.py      data and constraints only
services/      writes — async, keyword-only functions
selectors/     reads — async queries, never write
apis.py        thin views: validate → call service/selector → serialize
```

## Develop

```bash
task test            # fast: in-memory SQLite, no services needed
task test:coverage   # enforces ≥97%
task check:all       # ruff, mypy, migrations, bandit, tests + coverage, import-linter
task check:security  # dependency CVEs + secrets + Dockerfile misconfig
task check:image     # build and scan the production image
task --list          # everything else
```

## Learn more

[Getting started](docs/getting-started.md) ·
[Architecture](docs/architecture.md) ·
[Auth & RBAC](docs/auth-rbac.md) ·
[Caching](docs/caching.md) ·
[Middleware](docs/middleware.md) ·
[Telemetry](docs/telemetry.md) ·
[Testing](docs/testing.md) ·
[Infrastructure](infra/README.md) ·
[CI/CD](docs/cicd.md)

AI agents start at [AGENTS.md](AGENTS.md). Licensed under [MIT](LICENSE).
