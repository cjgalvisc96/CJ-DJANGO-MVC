"""Tests for JSON logging + the request-log middleware."""

import json
import logging

from django.http import HttpResponse
from django.test import RequestFactory

from apps.common.logging import JsonFormatter, RequestLogMiddleware


def test_json_formatter_includes_extra_and_exc_info() -> None:
    formatter = JsonFormatter()
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="event",
            args=(),
            exc_info=None,
        )
        record.custom_field = "hello"
        import sys

        record.exc_info = sys.exc_info()
        payload = json.loads(formatter.format(record))

    assert payload["message"] == "event"
    assert payload["level"] == "ERROR"
    assert payload["custom_field"] == "hello"
    assert "exc_info" in payload


async def test_request_log_middleware_sets_request_id() -> None:
    async def get_response(request: object) -> HttpResponse:
        return HttpResponse("ok")

    middleware = RequestLogMiddleware(get_response)
    request = RequestFactory().get("/health/")
    response = await middleware(request)

    assert response["X-Request-ID"]
    assert request.request_id == response["X-Request-ID"]


async def test_request_log_middleware_preserves_incoming_request_id() -> None:
    async def get_response(request: object) -> HttpResponse:
        return HttpResponse("ok")

    middleware = RequestLogMiddleware(get_response)
    request = RequestFactory().get("/health/", headers={"X-Request-ID": "abc-123"})
    response = await middleware(request)

    assert response["X-Request-ID"] == "abc-123"
