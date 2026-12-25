"""User HTTP APIs (async, Styleguide one-class-per-operation).

Views are thin: they validate input with nested serializers, delegate to
services/selectors, and serialize the result. No business logic here.
"""

from typing import Any, ClassVar
from uuid import UUID

from adrf.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.cache import JsonDictSerializer, cached
from apps.common.pagination import MAX_LIMIT
from apps.users.auth.permissions import HasRole
from apps.users.models import Role
from apps.users.selectors import user_get, user_list

USER_CACHE_TTL = 300  # seconds; invalidated on writes (see apps.users.services)


class UserOutputSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    username = serializers.CharField()
    roles = serializers.ListField(child=serializers.CharField())
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()


class UserMeApi(APIView):
    """Return the currently authenticated user (synced from the token).

    Not cached: authentication already syncs the user row on every request, so
    the DB read happens regardless — caching here would only add staleness.
    """

    @extend_schema(operation_id="users_me", responses=UserOutputSerializer)
    async def get(self, request: Request) -> Response:
        return Response(UserOutputSerializer(request.user).data)


class UserListApi(APIView):
    """List users (admin only) with search/role filters and pagination."""

    permission_classes: ClassVar[list] = [HasRole(Role.ADMIN)]

    class FilterSerializer(serializers.Serializer):
        search = serializers.CharField(required=False)
        role = serializers.ChoiceField(choices=Role.choices, required=False)
        limit = serializers.IntegerField(required=False, min_value=1, max_value=MAX_LIMIT)
        offset = serializers.IntegerField(required=False, min_value=0)

    @extend_schema_serializer(component_name="UserPage")
    class OutputSerializer(serializers.Serializer):
        items = UserOutputSerializer(many=True)
        total = serializers.IntegerField()
        limit = serializers.IntegerField()
        offset = serializers.IntegerField()

    @extend_schema(
        operation_id="users_list",
        parameters=[FilterSerializer],
        responses=OutputSerializer,
    )
    async def get(self, request: Request) -> Response:
        filters = self.FilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)

        page = await user_list(**filters.validated_data)
        return Response(self.OutputSerializer(page).data)


class UserDetailApi(APIView):
    """Retrieve a single user by id (admin only). Read-through cached in Redis
    (``users:<id>``); writes invalidate the entry (see apps.users.services)."""

    permission_classes: ClassVar[list] = [HasRole(Role.ADMIN)]

    @extend_schema(
        operation_id="users_detail",
        responses={200: UserOutputSerializer, 404: OpenApiResponse(description="Not found")},
    )
    async def get(self, request: Request, user_id: UUID) -> Response:
        async def produce() -> dict[str, Any]:
            user = await user_get(user_id=user_id)
            if user is None:
                raise NotFound("User not found.")
            return UserOutputSerializer(user).data

        payload = await cached(
            namespace="users",
            key=str(user_id),
            produce=produce,
            serializer=JsonDictSerializer(),
            ttl=USER_CACHE_TTL,
        )
        return Response(payload)
