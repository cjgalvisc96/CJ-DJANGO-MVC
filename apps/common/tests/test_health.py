"""Tests for the /health endpoint (DB + cache pings)."""

import asyncio

import pytest
from django.test import AsyncClient

from apps.common import health


class _FakeCache:
    def __init__(self, ok: bool) -> None:
        self._ok = ok

    async def ping(self) -> bool:
        if not self._ok:
            raise RuntimeError("redis down")
        return True


@pytest.fixture
def client() -> AsyncClient:
    return AsyncClient()


@pytest.mark.django_db(transaction=True)
async def test_health_ok(client: AsyncClient, monkeypatch) -> None:
    monkeypatch.setattr(health, "get_cache", lambda: _FakeCache(ok=True))
    response = await client.get("/health/")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": True, "cache": True}


@pytest.mark.django_db(transaction=True)
async def test_health_stays_up_but_degraded_when_cache_down(
    client: AsyncClient, monkeypatch, caplog
) -> None:
    monkeypatch.setattr(health, "get_cache", lambda: _FakeCache(ok=False))
    response = await client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "degraded", "checks": {"database": True, "cache": False}}
    assert "redis down" in caplog.text


@pytest.mark.django_db(transaction=True)
async def test_health_does_not_hang_on_an_unresponsive_cache(
    client: AsyncClient, monkeypatch
) -> None:
    class _HangingCache:
        async def ping(self) -> bool:
            await asyncio.Event().wait()
            return True

    monkeypatch.setattr(health, "HEALTH_TIMEOUT", 0.2)
    monkeypatch.setattr(health, "get_cache", _HangingCache)
    response = await client.get("/health/")
    assert response.status_code == 200
    assert response.json()["checks"]["cache"] is False


@pytest.mark.django_db(transaction=True)
async def test_health_unavailable_when_db_down(client: AsyncClient, monkeypatch, caplog) -> None:
    def boom() -> None:
        raise RuntimeError("db down")

    monkeypatch.setattr(health.HealthApi, "_ping_db", staticmethod(boom))
    monkeypatch.setattr(health, "get_cache", lambda: _FakeCache(ok=True))
    response = await client.get("/health/")
    assert response.status_code == 503
    assert response.json()["checks"]["database"] is False
    assert "db down" in caplog.text
    assert "db down" not in response.text
