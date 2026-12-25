# Getting started

## Requirements

- Python 3.15+, [uv](https://docs.astral.sh/uv/),
  [go-task](https://taskfile.dev/), Docker.

## Bootstrap

```bash
task env:create        # uv sync (dev+test groups) + copy .env
task docker:up         # postgres + redis + keycloak + app (migrates & seeds)
curl localhost:8001/health/
```

`task docker:up` brings up the whole stack; the one-shot `migrate` container
runs the migrations and seeds demo users, then `app` serves the ASGI app on :8000. Keycloak imports a realm
(`cj-realm`) seeded with two users.

## Run the app locally (without the app container)

```bash
task docker:up         # you still need postgres/redis/keycloak
task migrate
task seed
task run               # uvicorn config.asgi:application --reload
```

## Exercise auth & RBAC

```bash
ADMIN=$(task kc:token -- admin@example.com admin)
MEMBER=$(task kc:token -- member@example.com member)

curl -H "Authorization: Bearer $MEMBER" localhost:8001/api/v1/users/me/   # 200
curl -H "Authorization: Bearer $MEMBER" localhost:8001/api/v1/users/      # 403 (admin only)
curl -H "Authorization: Bearer $ADMIN"  localhost:8001/api/v1/users/      # 200
```

In `local`/`test` settings a **dev bypass** is enabled: send `X-Dev-Sub` and
`X-Dev-Roles` headers instead of a real JWT.

## Everyday tasks

```bash
task check:all      # every gate, tests + coverage included
task test           # pytest (parallel + randomized)
task test:coverage  # enforce ≥97% coverage
task check:security # vulnerability / secret / misconfig scan
task remove:cache   # clear all tool caches
task docker:prune   # wipe containers/volumes/network — reset from scratch
```
