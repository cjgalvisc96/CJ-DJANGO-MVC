# Middleware

All middleware is async-capable and lives in `apps/common`.

## Request logging (`logging.RequestLogMiddleware`)

Attaches an `X-Request-ID` (honoring an incoming one) and logs one structured
JSON line per request: method, path, status, `elapsed_ms`, `request_id`.

## Content-size guard (`middleware.ContentSizeLimitMiddleware`)

Rejects requests whose `Content-Length` exceeds `MAX_REQUEST_BODY_SIZE`
(default 2 MB) with **413** and a `{"message","extra"}` body.

| Setting                 | Env var                 | Default |
|-------------------------|-------------------------|---------|
| `MAX_REQUEST_BODY_SIZE` | `MAX_REQUEST_BODY_SIZE` | 2 MB    |

## Rate limit (`middleware.RateLimitMiddleware`)

Fixed-window per-client (IP / `X-Forwarded-For`) limiter backed by Redis. Over
the limit → **429** with a `Retry-After` header. **Fails open** if Redis is
unavailable (a cache outage never takes the API down).

| Setting                        | Env var                     | Default |
|--------------------------------|-----------------------------|---------|
| `RATE_LIMIT["ENABLE"]`         | `RATE_LIMIT_ENABLE`         | `true`  |
| `RATE_LIMIT["REQUESTS"]`       | `RATE_LIMIT_REQUESTS`       | `100`   |
| `RATE_LIMIT["WINDOW_SECONDS"]` | `RATE_LIMIT_WINDOW_SECONDS` | `60`    |

Rate limiting is disabled in `test` settings (covered by dedicated unit tests
with a fake Redis).

## Order

```
RequestLogMiddleware        # outermost: correlation id + access log
ContentSizeLimitMiddleware  # reject oversized bodies early
RateLimitMiddleware         # throttle before doing work
django.middleware.security.SecurityMiddleware
...
```
