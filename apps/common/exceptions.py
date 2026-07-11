"""Application error hierarchy + DRF exception handler (Styleguide §Errors)."""

from typing import Any

from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions as drf_exceptions
from rest_framework.response import Response
from rest_framework.serializers import as_serializer_error
from rest_framework.views import exception_handler


class ApplicationError(Exception):
    """Base domain error. Raised from services; rendered as HTTP 400 by default."""

    def __init__(self, message: str, extra: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.extra = extra or {}


def custom_exception_handler(exc: Exception, ctx: dict[str, Any]) -> Response | None:
    """Uniform ``{"message", "extra"}`` error body.

    Normalizes Django's ``ValidationError``/``PermissionDenied``/``Http404`` and our
    ``ApplicationError`` into DRF exceptions, then shapes the response payload.
    """
    if isinstance(exc, DjangoValidationError):
        exc = drf_exceptions.ValidationError(as_serializer_error(exc))
    if isinstance(exc, Http404):
        exc = drf_exceptions.NotFound()
    if isinstance(exc, PermissionDenied):
        exc = drf_exceptions.PermissionDenied()
    if isinstance(exc, ApplicationError):
        return Response(
            {"message": exc.message, "extra": exc.extra},
            status=drf_exceptions.ValidationError.status_code,
        )

    response = exception_handler(exc, ctx)
    if response is None:
        return None

    if isinstance(response.data, dict) and "message" in response.data:
        return response

    if isinstance(exc, drf_exceptions.ValidationError):
        response.data = {"message": "Validation error", "extra": {"fields": response.data}}
    else:
        detail = getattr(exc, "detail", None) or response.data
        message = detail if isinstance(detail, str) else str(detail)
        response.data = {"message": message, "extra": {}}
    return response
