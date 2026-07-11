"""Liveness/readiness endpoint — pings Postgres and Redis."""

from typing import ClassVar

from adrf.views import APIView
from asgiref.sync import sync_to_async
from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.cache import get_cache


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
            "database": await self._check_db(),
            "cache": await self._check_cache(),
        }
        healthy = all(checks.values())
        code = status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response({"status": "ok" if healthy else "degraded", "checks": checks}, status=code)

    async def _check_db(self) -> bool:
        try:
            await sync_to_async(self._ping_db, thread_sensitive=True)()
        except Exception:
            return False
        return True

    @staticmethod
    def _ping_db() -> None:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

    async def _check_cache(self) -> bool:
        try:
            return await get_cache().ping()
        except Exception:
            return False
