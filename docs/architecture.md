# Architecture

A **modular monolith** organized as flat Django apps, following the HackSoft
Django-Styleguide: business logic lives in `services/` and `selectors/`, APIs are
thin, and serializers map data — never the ORM directly.

## Layers per app

```
apps/<app>/
  models.py       # data + constraints only (no business logic)
  services/       # WRITE side — package; keyword-only async functions
  selectors/      # READ side — package; async queries, no writes
  apis.py         # thin adrf views; validate → call service/selector → serialize
  urls.py
  tests/
```

`services/` and `selectors/` are **directory packages** whose `__init__.py`
re-exports public callables, so imports stay flat:
`from apps.users.services import user_create`.

## Rules (enforced by import-linter)

- **Feature apps are independent.** `apps.users` may not import another feature
  app; `apps.common` is the only shared kernel, and it imports none of them.
- **Models never import services/apis.** Logic stays out of models.
- **Selectors never import services.** Reads don't trigger writes.

Run the contracts: `task check:architecture` (`lint-imports`).

## Async end-to-end

Everything is `async`/`await`: `adrf` async views/serializers/permissions, an
async Keycloak authenticator, async services/selectors over Django's async ORM
(`aget`/`acreate`/`asave`/`async for`), an async Redis cache, served over ASGI.
Sync-only APIs (e.g. `full_clean`) are wrapped in `asgiref.sync.sync_to_async`.

DRF invokes authentication synchronously; `adrf` runs `initial()` inside a
`sync_to_async` worker thread, so the Keycloak authenticator is a thin sync shell
that drives the async verify + user-sync pipeline via `async_to_sync`.

## The shared kernel (`apps/common`)

- `models.BaseModel` — UUID pk, `created_at`/`updated_at`, soft-delete.
- `cache.py` — namespace-aware async `RedisCache` + read-through `cached()`.
- `middleware.py` — content-size guard + Redis rate limiter.
- `exceptions.py` — `ApplicationError` + a DRF handler shaping `{"message","extra"}`.
- `logging.py` — JSON formatter + request-id middleware.
- `health.py` — `/health/`: `503` when the database is down; a Redis outage is `degraded`
  with a `200`, because the cache fails open.
- `pagination.py` — async limit/offset `Page`.
- `services/model_update.py` — the canonical async update helper;
  returns `(instance, has_updated)`.
