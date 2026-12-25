"""Tests for the ApplicationError hierarchy + custom exception handler."""

from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions as drf_exceptions

from apps.common.exceptions import ApplicationError, custom_exception_handler

CTX: dict = {"view": None, "request": None}


def test_application_error_stores_message_and_extra() -> None:
    err = ApplicationError("boom", extra={"k": "v"})
    assert err.message == "boom"
    assert err.extra == {"k": "v"}
    assert str(err) == "boom"


def test_application_error_defaults_extra_to_empty() -> None:
    assert ApplicationError("x").extra == {}


def test_handler_application_error() -> None:
    response = custom_exception_handler(ApplicationError("nope", extra={"a": 1}), CTX)
    assert response is not None
    assert response.status_code == 400
    assert response.data == {"message": "nope", "extra": {"a": 1}}


def test_handler_django_validation_error() -> None:
    response = custom_exception_handler(DjangoValidationError("bad"), CTX)
    assert response is not None
    assert response.status_code == 400
    assert response.data["message"] == "Validation error"
    assert "fields" in response.data["extra"]


def test_handler_http404_becomes_404() -> None:
    response = custom_exception_handler(Http404(), CTX)
    assert response is not None
    assert response.status_code == 404
    assert "message" in response.data


def test_handler_django_permission_denied_becomes_403() -> None:
    response = custom_exception_handler(PermissionDenied(), CTX)
    assert response is not None
    assert response.status_code == 403


def test_handler_drf_not_found() -> None:
    response = custom_exception_handler(drf_exceptions.NotFound("gone"), CTX)
    assert response is not None
    assert response.status_code == 404
    assert response.data["message"] == "gone"


def test_handler_returns_none_for_unhandled() -> None:
    assert custom_exception_handler(RuntimeError("unhandled"), CTX) is None


def test_handler_validation_error_on_a_field_named_message() -> None:
    exc = drf_exceptions.ValidationError({"message": ["This field is required."]})
    response = custom_exception_handler(exc, CTX)
    assert response is not None
    assert response.data == {
        "message": "Validation error",
        "extra": {"fields": {"message": ["This field is required."]}},
    }
