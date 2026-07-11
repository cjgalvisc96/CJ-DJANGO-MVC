"""UserDetailApi read-through caching + write invalidation (fake Redis)."""

import pytest
from django.test import AsyncClient

import apps.common.cache as cache_module
from apps.common.cache import RedisCache
from apps.users.services import user_create, user_update

ADMIN = {"X-Dev-Sub": "kc-admin", "X-Dev-Roles": "admin", "X-Dev-Email": "a@example.com"}


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = value

    async def delete(self, key: str) -> None:
        self.store.pop(key, None)


@pytest.fixture
def fake_redis(monkeypatch) -> _FakeRedis:
    redis = _FakeRedis()
    cache = RedisCache(redis, namespaces=("users", "auth"))
    monkeypatch.setattr(cache_module, "get_cache", lambda: cache)
    return redis


@pytest.fixture
def client() -> AsyncClient:
    return AsyncClient()


@pytest.mark.django_db(transaction=True)
async def test_detail_is_cached_and_served_from_cache(
    client: AsyncClient, fake_redis: _FakeRedis
) -> None:
    user = await user_create(email="c@example.com", username="c")
    user_id = str(user.pk)

    first = await client.get(f"/api/v1/users/{user_id}/", headers=ADMIN)
    assert first.status_code == 200
    assert f"users:{user_id}" in fake_redis.store  # stored on first read

    # Delete the row: a second read must still answer — from the cache.
    await user.adelete()
    second = await client.get(f"/api/v1/users/{user_id}/", headers=ADMIN)
    assert second.status_code == 200
    assert second.json()["email"] == "c@example.com"


@pytest.mark.django_db(transaction=True)
async def test_user_update_invalidates_cached_detail(
    client: AsyncClient, fake_redis: _FakeRedis
) -> None:
    user = await user_create(email="c@example.com", username="c")

    await client.get(f"/api/v1/users/{user.pk}/", headers=ADMIN)
    assert f"users:{user.pk}" in fake_redis.store

    await user_update(user=user, data={"username": "renamed"})
    assert f"users:{user.pk}" not in fake_redis.store  # invalidated on write

    fresh = await client.get(f"/api/v1/users/{user.pk}/", headers=ADMIN)
    assert fresh.json()["username"] == "renamed"
