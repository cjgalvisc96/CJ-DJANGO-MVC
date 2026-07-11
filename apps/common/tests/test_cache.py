"""Unit tests for the namespace-aware async cache + read-through helper."""

import pytest

from apps.common.cache import RedisCache, cached


class FakeRedis:
    """Minimal in-memory async stand-in for redis.asyncio.Redis."""

    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = value

    async def delete(self, key: str) -> None:
        self.store.pop(key, None)

    async def ping(self) -> bool:
        return True


class StrSerializer:
    def dump(self, value: str) -> str:
        return value

    def load(self, raw: str) -> str:
        return raw


async def test_key_namespacing() -> None:
    cache = RedisCache(FakeRedis(), namespaces=("users",))
    await cache.set("users", "1", "alice")
    assert await cache.get("users", "1") == "alice"


async def test_unknown_namespace_rejected() -> None:
    cache = RedisCache(FakeRedis(), namespaces=("users",))
    with pytest.raises(ValueError, match="Unknown cache namespace"):
        await cache.get("tasks", "1")


async def test_invalidate_removes_key() -> None:
    cache = RedisCache(FakeRedis(), namespaces=("users",))
    await cache.set("users", "1", "alice")
    await cache.invalidate("users", "1")
    assert await cache.get("users", "1") is None


async def test_disabled_cache_is_noop() -> None:
    cache = RedisCache(FakeRedis(), enabled=False, namespaces=("users",))
    await cache.set("users", "1", "alice")
    assert await cache.get("users", "1") is None
    assert await cache.ping() is True


async def test_cached_read_through() -> None:
    cache = RedisCache(FakeRedis(), namespaces=("users",))
    calls = {"n": 0}

    async def produce() -> str:
        calls["n"] += 1
        return "computed"

    first = await cached(
        namespace="users", key="k", produce=produce, serializer=StrSerializer(), cache=cache
    )
    second = await cached(
        namespace="users", key="k", produce=produce, serializer=StrSerializer(), cache=cache
    )
    assert first == second == "computed"
    assert calls["n"] == 1  # second call served from cache
