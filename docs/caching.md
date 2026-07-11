# Caching (Redis)

A namespace-aware **async** cache wrapper over `redis.asyncio`, plus a
read-through helper.

## RedisCache

```python
from apps.common.cache import get_cache

cache = get_cache()                       # process-wide singleton (one client)
await cache.set("users", user_id, json)   # stored as "users:<user_id>"
value = await cache.get("users", user_id)
await cache.invalidate("users", user_id)
```

Keys are stored as `<namespace>:<key>`. Namespaces are validated against the
allow-list `CACHE_NAMESPACES` (default `users,auth`) — an unknown namespace
raises, preventing accidental key sprawl.

## Read-through

```python
from apps.common.cache import cached

user = await cached(
    namespace="users",
    key=str(user_id),
    produce=lambda: load_user(user_id),   # async callable, only on miss
    serializer=my_serializer,             # dump/load between object and str
    ttl=300,
)
```

## Configuration

| Setting            | Env var           | Default              |
|--------------------|-------------------|----------------------|
| `REDIS_URL`        | `REDIS_URL`       | `redis://localhost:6379/0` |
| `CACHE_ENABLE`     | `CACHE_ENABLE`    | `true`               |
| `CACHE_NAMESPACES` | `CACHE_NAMESPACES`| `users,auth`         |

When `CACHE_ENABLE=false`, all operations are no-ops (get returns `None`) — handy
for tests or degraded-mode operation.

The JWKS used for token verification is cached under the `auth` namespace.

## Where it's used

- **`GET /api/v1/users/<id>/`** — read-through cached as `users:<id>` (TTL 300s);
  `user_update` / `user_sync_from_claims` invalidate the entry on writes.
- **JWKS** (`auth:jwks`) — Keycloak signing keys, TTL `KEYCLOAK_JWKS_TTL`.

## Failure semantics (fail open)

A Redis outage never takes a request down:

- `cached()` serves uncached (calls `produce` directly) if get/set fails.
- `invalidate_safely()` logs and continues — the entry goes stale until TTL.
- JWKS lookups fall back to fetching directly from Keycloak.
