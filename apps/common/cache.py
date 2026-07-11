"""Namespace-aware async Redis cache.

Ported from the reference project's ``RedisCache`` (keys stored as
``<namespace>:<key>``) plus a read-through ``cached()`` helper. Uses
``redis.asyncio`` directly so every call is awaitable end-to-end.
"""

from collections.abc import Awaitable, Callable
from typing import Protocol

from django.conf import settings
from redis.asyncio import Redis


class Serializer[T](Protocol):
    """Turns a cached value to/from its stored string form."""

    def dump(self, value: T) -> str: ...
    def load(self, raw: str) -> T: ...


class RedisCache:
    def __init__(
        self,
        redis: Redis,
        *,
        enabled: bool = True,
        namespaces: tuple[str, ...] = (),
    ) -> None:
        self._redis = redis
        self._enabled = enabled
        self._namespaces = set(namespaces)

    def _key(self, namespace: str, key: str) -> str:
        if self._namespaces and namespace not in self._namespaces:
            raise ValueError(f"Unknown cache namespace: {namespace}")
        return f"{namespace}:{key}"

    async def get(self, namespace: str, key: str) -> str | None:
        if not self._enabled:
            return None
        value = await self._redis.get(self._key(namespace, key))
        return value.decode() if isinstance(value, bytes) else value

    async def set(self, namespace: str, key: str, value: str, *, ttl: int = 300) -> None:
        if not self._enabled:
            return
        await self._redis.set(self._key(namespace, key), value, ex=ttl)

    async def invalidate(self, namespace: str, key: str) -> None:
        if not self._enabled:
            return
        await self._redis.delete(self._key(namespace, key))

    async def ping(self) -> bool:
        if not self._enabled:
            return True
        return bool(await self._redis.ping())

    async def close(self) -> None:
        await self._redis.aclose()


_cache: RedisCache | None = None


def get_cache() -> RedisCache:
    """Return the process-wide async cache (one Redis client, lazily built)."""
    global _cache
    if _cache is None:
        _cache = RedisCache(
            Redis.from_url(settings.REDIS_URL),
            enabled=settings.CACHE_ENABLE,
            namespaces=settings.CACHE_NAMESPACES,
        )
    return _cache


async def cached[T](
    *,
    namespace: str,
    key: str,
    produce: Callable[[], Awaitable[T]],
    serializer: Serializer[T],
    ttl: int = 300,
    cache: RedisCache | None = None,
) -> T:
    """Read-through cache: return the cached value or produce, store, and return it."""
    cache = cache or get_cache()
    hit = await cache.get(namespace, key)
    if hit is not None:
        return serializer.load(hit)
    value = await produce()
    await cache.set(namespace, key, serializer.dump(value), ttl=ttl)
    return value
