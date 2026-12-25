"""Health endpoint: 503 only when a dependency the service cannot work without is down.

The database is required. The cache is not (reads and rate limiting fail open), so its outage is
reported as ``degraded`` with a 200. The endpoint is public: causes go to the logs only.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import ClassVar

from adrf.views import APIView
from asgiref.sync import sync_to_async
from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.cache import get_cache

logger = logging.getLogger(__name__)

HEALTH_TIMEOUT = 2  # seconds, per check


class HealthApi(APIView):
    authentication_classes: ClassVar[list] = []
    permission_classes: ClassVar[list] = []

    @extend_schema(
        operation_id="health",
        responses=inline_serializer(
            name="Health",
            fields={
                "status": serializers.CharField(),
                "checks": inline_serializer(
                    name="HealthChecks",
                    fields={
                        "database": serializers.BooleanField(),
                        "cache": serializers.BooleanField(),
                    },
                ),
            },
        ),
    )
    async def get(self, request: Request) -> Response:
        checks = {
            "database": await self._check("database", sync_to_async(self._ping_db)),
            "cache": await self._check("cache", get_cache().ping),
        }
        code = status.HTTP_200_OK if checks["database"] else status.HTTP_503_SERVICE_UNAVAILABLE
        body = {"status": "ok" if all(checks.values()) else "degraded", "checks": checks}
        return Response(body, status=code)

    @staticmethod
    async def _check(name: str, ping: Callable[[], Awaitable[object]]) -> bool:
        try:
            async with asyncio.timeout(HEALTH_TIMEOUT):
                await ping()
        except Exception:
            logger.exception("health.degraded", extra={"check": name})
            return False
        return True

    @staticmethod
    def _ping_db() -> None:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
