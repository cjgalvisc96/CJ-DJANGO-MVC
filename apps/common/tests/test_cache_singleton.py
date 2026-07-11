"""Cover the disabled-cache no-ops, close(), and the get_cache() singleton."""

import apps.common.cache as cache_module
from apps.common.cache import RedisCache, get_cache


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}
        self.closed = False

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = value

    async def delete(self, key: str) -> None:
        self.store.pop(key, None)

    async def aclose(self) -> None:
        self.closed = True


async def test_disabled_set_and_invalidate_are_noops() -> None:
    redis = _FakeRedis()
    cache = RedisCache(redis, enabled=False, namespaces=("users",))
    await cache.set("users", "1", "x")
    await cache.invalidate("users", "1")
    assert redis.store == {}


async def test_close_closes_redis() -> None:
    redis = _FakeRedis()
    await RedisCache(redis).close()
    assert redis.closed is True


def test_get_cache_returns_singleton(monkeypatch) -> None:
    monkeypatch.setattr(cache_module, "_cache", None)
    first = get_cache()
    second = get_cache()
    assert first is second
    assert isinstance(first, RedisCache)
