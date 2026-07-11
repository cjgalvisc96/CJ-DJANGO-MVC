"""User HTTP APIs (async, Styleguide one-class-per-operation).

Views are thin: they validate input with nested serializers, delegate to
services/selectors, and serialize the result. No business logic here.
"""

from typing import Any, ClassVar, cast

from adrf.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.cache import JsonDictSerializer, cached
from apps.users.auth.permissions import HasRole
from apps.users.models import Role, User
from apps.users.selectors import user_get, user_list

USER_CACHE_TTL = 300  # seconds; invalidated on writes (see apps.users.services)


class UserOutputSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    username = serializers.CharField()
    roles = serializers.ListField(child=serializers.CharField())
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()


def _serialize_user(user: User) -> dict[str, Any]:
    return UserOutputSerializer(user).data


class MeApi(APIView):
    """Return the currently authenticated user (synced from the token).

    Not cached: authentication already syncs the user row on every request, so
    the DB read happens regardless — caching here would only add staleness.
    """

    @extend_schema(operation_id="users_me", responses=UserOutputSerializer)
    async def get(self, request: Request) -> Response:
        return Response(_serialize_user(cast(User, request.user)))


class UserListApi(APIView):
    """List users (admin only) with search/role filters and pagination."""

    permission_classes: ClassVar[list] = [HasRole(Role.ADMIN)]

    class FilterSerializer(serializers.Serializer):
        search = serializers.CharField(required=False)
        role = serializers.ChoiceField(choices=Role.choices, required=False)
        limit = serializers.IntegerField(required=False, min_value=1, max_value=100)
        offset = serializers.IntegerField(required=False, min_value=0)

    @extend_schema(
        operation_id="users_list",
        parameters=[FilterSerializer],
        responses=inline_serializer(
            name="UserPage",
            fields={
                "items": UserOutputSerializer(many=True),
                "total": serializers.IntegerField(),
                "limit": serializers.IntegerField(),
                "offset": serializers.IntegerField(),
            },
        ),
    )
    async def get(self, request: Request) -> Response:
        filters = self.FilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        data = filters.validated_data

        page = await user_list(
            search=data.get("search"),
            role=data.get("role"),
            limit=data.get("limit", 20),
            offset=data.get("offset", 0),
        )
        return Response(
            {
                "items": [_serialize_user(u) for u in page.items],
                "total": page.total,
                "limit": page.limit,
                "offset": page.offset,
            }
        )


class UserDetailApi(APIView):
    """Retrieve a single user by id (admin only). Read-through cached in Redis
    (``users:<id>``); writes invalidate the entry (see apps.users.services)."""

    permission_classes: ClassVar[list] = [HasRole(Role.ADMIN)]

    @extend_schema(
        operation_id="users_detail",
        responses={200: UserOutputSerializer, 404: OpenApiResponse(description="Not found")},
    )
    async def get(self, request: Request, user_id: str) -> Response:
        async def produce() -> dict[str, Any]:
            user = await user_get(user_id=user_id)
            if user is None:
                raise NotFound("User not found.")
            return _serialize_user(user)

        payload = await cached(
            namespace="users",
            key=str(user_id),
            produce=produce,
            serializer=JsonDictSerializer(),
            ttl=USER_CACHE_TTL,
        )
        return Response(payload)
