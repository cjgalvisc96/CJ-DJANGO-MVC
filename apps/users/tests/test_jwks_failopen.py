"""JWKS lookups must fail open when Redis is unavailable (auth stays up)."""

from typing import Any

from apps.users.auth import jwks as jwks_module

JWKS = {"keys": [{"kid": "k1", "kty": "RSA"}]}


class _BrokenCache:
    async def get(self, ns: str, key: str) -> str | None:
        raise ConnectionError("redis down")

    async def set(self, ns: str, key: str, value: str, *, ttl: int = 300) -> None:
        raise ConnectionError("redis down")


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


async def test_get_jwks_survives_cache_read_failure(monkeypatch) -> None:
    monkeypatch.setattr(jwks_module, "get_cache", lambda: _BrokenCache())
    monkeypatch.setattr(jwks_module.httpx, "AsyncClient", _FakeAsyncClient)
    assert await jwks_module.get_jwks() == JWKS


async def test_get_jwks_survives_cache_write_failure(monkeypatch) -> None:
    monkeypatch.setattr(jwks_module, "get_cache", lambda: _BrokenCache())
    monkeypatch.setattr(jwks_module.httpx, "AsyncClient", _FakeAsyncClient)
    # force_refresh skips the read path; the failing write must still be tolerated.
    assert await jwks_module.get_jwks(force_refresh=True) == JWKS
