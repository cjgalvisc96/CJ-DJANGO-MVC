"""Tests for the content-size and rate-limit middleware."""

import json

from django.http import HttpResponse
from django.test import RequestFactory, override_settings

from apps.common import middleware as mw
from apps.common.middleware import ContentSizeLimitMiddleware, RateLimitMiddleware

rf = RequestFactory()


async def _ok(request: object) -> HttpResponse:
    return HttpResponse("ok")


# -- content size ----------------------------------------------------------- #


@override_settings(MAX_REQUEST_BODY_SIZE=100)
async def test_content_size_allows_small_body() -> None:
    middleware = ContentSizeLimitMiddleware(_ok)
    request = rf.post("/x", data="a", content_type="text/plain")
    response = await middleware(request)
    assert response.status_code == 200


@override_settings(MAX_REQUEST_BODY_SIZE=10)
async def test_content_size_rejects_large_body() -> None:
    middleware = ContentSizeLimitMiddleware(_ok)
    request = rf.post("/x", data="x" * 50, content_type="text/plain")
    response = await middleware(request)
    assert response.status_code == 413
    assert json.loads(response.content)["message"] == "Request body too large."


@override_settings(MAX_REQUEST_BODY_SIZE=10)
async def test_content_size_ignores_invalid_header() -> None:
    middleware = ContentSizeLimitMiddleware(_ok)
    request = rf.get("/x")
    request.META["CONTENT_LENGTH"] = "not-a-number"
    response = await middleware(request)
    assert response.status_code == 200


# -- rate limit ------------------------------------------------------------- #


class _FakeRedis:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    async def expire(self, key: str, ttl: int) -> None:
        return None


class _BrokenRedis:
    async def incr(self, key: str) -> int:
        raise RuntimeError("redis down")

    async def expire(self, key: str, ttl: int) -> None:  # pragma: no cover
        return None


@override_settings(RATE_LIMIT={"ENABLE": True, "REQUESTS": 2, "WINDOW_SECONDS": 60})
async def test_rate_limit_blocks_after_threshold(monkeypatch) -> None:
    fake = _FakeRedis()
    monkeypatch.setattr(mw, "_get_redis", lambda: fake)
    middleware = RateLimitMiddleware(_ok)
    r1 = await middleware(rf.get("/x", REMOTE_ADDR="1.1.1.1"))
    r2 = await middleware(rf.get("/x", REMOTE_ADDR="1.1.1.1"))
    r3 = await middleware(rf.get("/x", REMOTE_ADDR="1.1.1.1"))
    assert (r1.status_code, r2.status_code) == (200, 200)
    assert r3.status_code == 429
    assert r3["Retry-After"] == "60"


@override_settings(RATE_LIMIT={"ENABLE": True, "REQUESTS": 1, "WINDOW_SECONDS": 60})
async def test_rate_limit_uses_forwarded_for(monkeypatch) -> None:
    fake = _FakeRedis()
    monkeypatch.setattr(mw, "_get_redis", lambda: fake)
    middleware = RateLimitMiddleware(_ok)
    await middleware(rf.get("/x", HTTP_X_FORWARDED_FOR="9.9.9.9, 10.0.0.1"))
    assert any("9.9.9.9" in key for key in fake.counts)


@override_settings(RATE_LIMIT={"ENABLE": False, "REQUESTS": 1, "WINDOW_SECONDS": 60})
async def test_rate_limit_disabled_passes_through(monkeypatch) -> None:
    monkeypatch.setattr(mw, "_get_redis", lambda: _FakeRedis())
    middleware = RateLimitMiddleware(_ok)
    for _ in range(5):
        assert (await middleware(rf.get("/x"))).status_code == 200


@override_settings(RATE_LIMIT={"ENABLE": True, "REQUESTS": 1, "WINDOW_SECONDS": 60})
async def test_rate_limit_fails_open_on_redis_error(monkeypatch) -> None:
    monkeypatch.setattr(mw, "_get_redis", lambda: _BrokenRedis())
    middleware = RateLimitMiddleware(_ok)
    response = await middleware(rf.get("/x", REMOTE_ADDR="2.2.2.2"))
    assert response.status_code == 200


def test_get_redis_singleton(monkeypatch) -> None:
    monkeypatch.setattr(mw, "_redis", None)
    assert mw._get_redis() is mw._get_redis()
