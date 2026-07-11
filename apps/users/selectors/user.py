"""Async read-side operations for users (Styleguide selectors layer)."""

from django.db.models import Q, QuerySet

from apps.common.pagination import Page, paginate
from apps.users.models import User


async def user_get(*, user_id: str) -> User | None:
    return await User.objects.filter(id=user_id, is_deleted=False).afirst()


async def user_get_by_keycloak_id(*, keycloak_id: str) -> User | None:
    return await User.objects.filter(keycloak_id=keycloak_id, is_deleted=False).afirst()


def _user_queryset(*, search: str | None, role: str | None) -> QuerySet[User]:
    qs = User.objects.filter(is_deleted=False).order_by("-created_at")
    if search:
        qs = qs.filter(Q(email__icontains=search) | Q(username__icontains=search))
    if role:
        # "roles JSON array contains this exact token" — portable across Postgres
        # and SQLite. Matching the quoted token (e.g. `"admin"`) avoids prefix
        # collisions like admin vs administrator. (JSONField `__contains` would be
        # more efficient but is Postgres-only, so it breaks local SQLite test runs.)
        qs = qs.filter(roles__icontains=f'"{role}"')
    return qs


async def user_list(
    *,
    search: str | None = None,
    role: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> Page[User]:
    queryset = _user_queryset(search=search, role=role)
    return await paginate(queryset=queryset, limit=limit, offset=offset)
