"""RBAC permission classes reading roles from the verified token claims.

adrf detects a coroutine ``has_permission`` and awaits it, so these are async.
``HasRole`` / ``HasAnyRole`` are factories returning a permission class (the DRF
idiom for parameterized permissions).
"""

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.users.auth.claims import KeycloakClaims


def _roles(request: Request) -> frozenset[str]:
    claims = request.auth
    if isinstance(claims, KeycloakClaims):
        return claims.roles
    return frozenset()


def HasRole(role: str) -> type[BasePermission]:  # noqa: N802 (factory returns a class)
    class _HasRole(BasePermission):
        async def has_permission(self, request: Request, view: APIView) -> bool:  # type: ignore[override]
            return role in _roles(request)

    return _HasRole


def HasAnyRole(*roles: str) -> type[BasePermission]:  # noqa: N802
    required = frozenset(roles)

    class _HasAnyRole(BasePermission):
        async def has_permission(self, request: Request, view: APIView) -> bool:  # type: ignore[override]
            return bool(required & _roles(request))

    return _HasAnyRole
