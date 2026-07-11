"""Fail-open behavior: a Redis outage must never break reads or writes."""

import pytest

from apps.common.cache import JsonDictSerializer, RedisCache, cached, invalidate_safely


class _BrokenRedis:
    async def get(self, key: str) -> str | None:
        raise ConnectionError("redis down")

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        raise ConnectionError("redis down")

    async def delete(self, key: str) -> None:
        raise ConnectionError("redis down")


class _StrSerializer:
    def dump(self, value: str) -> str:
        return value

    def load(self, raw: str) -> str:
        return raw


@pytest.fixture
def broken_cache() -> RedisCache:
    return RedisCache(_BrokenRedis(), namespaces=("users",))


async def test_cached_serves_uncached_when_get_fails(broken_cache: RedisCache) -> None:
    async def produce() -> str:
        return "fresh"

    result = await cached(
        namespace="users", key="k", produce=produce, serializer=_StrSerializer(), cache=broken_cache
    )
    assert result == "fresh"


async def test_cached_returns_value_when_set_fails(broken_cache: RedisCache) -> None:
    # get raises (handled), produce runs, set raises (handled) — value still returned.
    async def produce() -> str:
        return "fresh"

    result = await cached(
        namespace="users", key="k", produce=produce, serializer=_StrSerializer(), cache=broken_cache
    )
    assert result == "fresh"


async def test_invalidate_safely_swallows_redis_errors(broken_cache: RedisCache) -> None:
    await invalidate_safely("users", "1", cache=broken_cache)  # must not raise


async def test_json_dict_serializer_roundtrip() -> None:
    serializer = JsonDictSerializer()
    payload = {"id": "abc", "roles": ["admin"], "active": True}
    assert serializer.load(serializer.dump(payload)) == payload
