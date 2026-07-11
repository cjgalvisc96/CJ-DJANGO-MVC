"""Tests for async JWKS fetching + Redis caching."""

import json
from typing import Any

from apps.users.auth import jwks as jwks_module

JWKS = {"keys": [{"kid": "k1", "kty": "RSA"}]}


class _FakeCache:
    def __init__(self, preset: str | None = None) -> None:
        self.store: dict[str, str] = {}
        if preset is not None:
            self.store["auth:jwks"] = preset
        self.sets = 0

    async def get(self, ns: str, key: str) -> str | None:
        return self.store.get(f"{ns}:{key}")

    async def set(self, ns: str, key: str, value: str, *, ttl: int = 300) -> None:
        self.sets += 1
        self.store[f"{ns}:{key}"] = value


class _FakeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return JWKS


class _FakeAsyncClient:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc: Any) -> None:
        return None

    async def get(self, url: str) -> _FakeResponse:
        return _FakeResponse()


async def test_get_jwks_cache_hit(monkeypatch) -> None:
    cache = _FakeCache(preset=json.dumps(JWKS))
    monkeypatch.setattr(jwks_module, "get_cache", lambda: cache)
    result = await jwks_module.get_jwks()
    assert result == JWKS
    assert cache.sets == 0  # served from cache, no store


async def test_get_jwks_cache_miss_fetches_and_stores(monkeypatch) -> None:
    cache = _FakeCache()
    monkeypatch.setattr(jwks_module, "get_cache", lambda: cache)
    monkeypatch.setattr(jwks_module.httpx, "AsyncClient", _FakeAsyncClient)
    result = await jwks_module.get_jwks()
    assert result == JWKS
    assert cache.sets == 1  # fetched then cached


async def test_get_jwks_force_refresh_skips_cache(monkeypatch) -> None:
    cache = _FakeCache(preset=json.dumps({"keys": []}))
    monkeypatch.setattr(jwks_module, "get_cache", lambda: cache)
    monkeypatch.setattr(jwks_module.httpx, "AsyncClient", _FakeAsyncClient)
    result = await jwks_module.get_jwks(force_refresh=True)
    assert result == JWKS  # ignored the cached empty set, refetched
