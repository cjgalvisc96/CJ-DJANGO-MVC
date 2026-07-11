# CJ Django MVC

An **async** Django modular-monolith built to the
[HackSoft Django-Styleguide](https://github.com/HackSoftware/Django-Styleguide),
with the tooling and infrastructure practices of a production DDD reference.

## What's inside

| Area           | Choice                                                                 |
|----------------|------------------------------------------------------------------------|
| Web framework  | Django 6 + DRF, **fully async** via `adrf` (ASGI/uvicorn)              |
| AuthN / AuthZ  | **Keycloak** OIDC bearer tokens → RBAC (`admin` / `member` realm roles)|
| Persistence    | **PostgreSQL** via Django's async ORM (`aget`/`acreate`/`asave`)      |
| Cache          | **Redis** — namespace-aware async wrapper + read-through `cached()`    |
| Edge           | Async rate-limit + request-size middleware, `/health`, JSON logging   |
| Quality        | ruff · mypy (django-stubs) · import-linter · pytest (≥97% coverage)   |
| Telemetry      | **OpenTelemetry** traces/metrics/logs → Grafana LGTM (`telemetry/`)   |
| Local infra    | docker-compose: Postgres + Redis + Keycloak (seeded realm) + app      |
| Cloud infra    | **Serverless AWS** via Terraform + Terragrunt (Lambda, Aurora SLv2…)  |

## Layout

```
apps/
  common/   # shared kernel: BaseModel, cache, middleware, exceptions, logging, health
  users/    # Keycloak auth + RBAC, User model, services/ selectors/ apis
config/     # settings/{base,local,production,test}, asgi/wsgi, urls
infra/      # terraform modules + terragrunt live/{dev,prod}
```

Start with **[Getting started](getting-started.md)**.
