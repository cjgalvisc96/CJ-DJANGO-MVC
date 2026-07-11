"""Async edge middleware: request-body size limit + Redis fixed-window rate limit.

Both are async-capable (they run in Django's native async stack) and shape their
error bodies to match the app's ``{"message", "extra"}`` convention.
"""

import time
from collections.abc import Awaitable, Callable

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from redis.asyncio import Redis

Handler = Callable[[HttpRequest], Awaitable[HttpResponse]]


class ContentSizeLimitMiddleware:
    """Reject requests whose declared body exceeds ``MAX_REQUEST_BODY_SIZE`` (413)."""

    async_capable = True
    sync_capable = False

    def __init__(self, get_response: Handler) -> None:
        self.get_response = get_response
        self.max_bytes: int = settings.MAX_REQUEST_BODY_SIZE
        if iscoroutinefunction(get_response):
            markcoroutinefunction(self)

    async def __call__(self, request: HttpRequest) -> HttpResponse:
        content_length = request.META.get("CONTENT_LENGTH")
        if content_length:
            try:
                size = int(content_length)
            except ValueError:
                size = 0
            if size > self.max_bytes:
                return JsonResponse(
                    {"message": "Request body too large.", "extra": {"max_bytes": self.max_bytes}},
                    status=413,
                )
        return await self.get_response(request)


_redis: Redis | None = None


def _get_redis() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.REDIS_URL)
    return _redis


class RateLimitMiddleware:
    """Fixed-window per-client rate limit backed by Redis (fails open on Redis error)."""

    async_capable = True
    sync_capable = False

    def __init__(self, get_response: Handler) -> None:
        self.get_response = get_response
        cfg = settings.RATE_LIMIT
        self.enabled: bool = cfg["ENABLE"]
        self.limit: int = cfg["REQUESTS"]
        self.window: int = cfg["WINDOW_SECONDS"]
        if iscoroutinefunction(get_response):
            markcoroutinefunction(self)

    async def __call__(self, request: HttpRequest) -> HttpResponse:
        if not self.enabled:
            return await self.get_response(request)

        window_id = int(time.time() // self.window)
        key = f"ratelimit:{self._client_id(request)}:{window_id}"
        try:
            redis = _get_redis()
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, self.window)
        except Exception:
            return await self.get_response(request)  # fail open if Redis is down

        if count > self.limit:
            response = JsonResponse(
                {
                    "message": "Rate limit exceeded.",
                    "extra": {"limit": self.limit, "window_seconds": self.window},
                },
                status=429,
            )
            response["Retry-After"] = str(self.window)
            return response
        return await self.get_response(request)

    @staticmethod
    def _client_id(request: HttpRequest) -> str:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "unknown")
