# CJ-DJANGO-MVC

An **async** Django modular-monolith following the
[HackSoft Django-Styleguide](https://github.com/HackSoftware/Django-Styleguide),
with the infra/quality practices of the `CJ-PY-MODULAR-MONOLITHIC` reference.

- **Auth & RBAC** via Keycloak (OIDC bearer tokens; realm roles `admin` / `member`).
- **Redis** cache (namespace-aware async wrapper + read-through `cached()` helper).
- **PostgreSQL** persistence via Django's async ORM (`aget`/`acreate`/`asave`).
- Served over **ASGI** (uvicorn); fully `async`/`await` end-to-end.
- **OpenTelemetry** traces + metrics + logs (`telemetry/`), with Grafana reports
  at **http://localhost:3001** when the stack is up (`OTEL_ENABLE`-gated).

## Architecture

Flat Styleguide layout — business logic in `services/` and `selectors/`
(directory packages), thin `adrf` APIs, `Serializer` over `ModelSerializer`.

```
apps/
  common/                 # shared kernel
    models.py             # BaseModel (UUID pk, timestamps, soft delete)
    cache.py              # async RedisCache + cached()
    services/ selectors/  # model_update, shared helpers
    exceptions.py logging.py health.py pagination.py
  users/                  # Keycloak auth + RBAC
    models.py             # custom User (keycloak_id, roles), Role choices
    auth/keycloak.py      # bearer-token verification (JWKS) -> claims -> synced user
    auth/permissions.py   # HasRole / HasAnyRole
    services/ selectors/  # user_create/update/sync, user_get/list
    apis.py urls.py
config/                   # settings/{base,local,production,test}, asgi/wsgi, urls
```

## Quick start

```bash
task env:create        # uv sync + copy .env
task docker:up         # postgres + redis + keycloak + app (migrates & seeds)
curl localhost:8001/health/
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

Local development also supports a **dev bypass** (enabled in `local`/`test`
settings): send `X-Dev-Sub` / `X-Dev-Roles` headers instead of a JWT.

Interactive API docs (OpenAPI/Swagger): **http://localhost:8001/api/docs/**
(schema at `/api/schema/`).

## Screenshots

| Swagger UI | RBAC: member gets 403 on an admin-only route |
|---|---|
| ![Swagger UI](docs/assets/screenshots/01-swagger-overview.png) | ![403 for member](docs/assets/screenshots/03-member-list-users-403.png) |
| **Django admin (Keycloak-synced users)** | **Grafana: traces** |
| ![Django admin](docs/assets/screenshots/07-django-admin-users.png) | ![Grafana traces](docs/assets/screenshots/09-grafana-traces.png) |

More in [docs/screenshots.md](docs/screenshots.md).

## Quality gates

```bash
task check:all     # ruff + mypy (django-stubs) + import-linter + bandit
task test          # pytest (in-memory SQLite; no services needed)
task trivy         # dependency CVEs + secrets + Dockerfile misconfig
```

## Docs

```bash
task docs:serve    # live docs at http://localhost:8003
task docs:build    # build the static site (strict)
```

## Requirements

Python 3.13+ (tested on 3.14), Docker, [uv](https://docs.astral.sh/uv/),
[go-task](https://taskfile.dev/).
