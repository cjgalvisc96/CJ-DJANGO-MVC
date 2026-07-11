"""Async write-side operations for users (Styleguide services layer)."""

from typing import Any

from asgiref.sync import sync_to_async

from apps.common.cache import invalidate_safely
from apps.common.services import model_update
from apps.users.models import User


async def user_create(
    *,
    email: str,
    username: str = "",
    keycloak_id: str | None = None,
    roles: list[str] | None = None,
    is_active: bool = True,
) -> User:
    user = User(
        email=email,
        username=username,
        keycloak_id=keycloak_id,
        roles=roles or [],
        is_active=is_active,
    )
    user.set_unusable_password()
    await sync_to_async(user.full_clean, thread_sensitive=True)()
    await user.asave()
    return user


async def user_update(*, user: User, data: dict[str, Any]) -> User:
    non_side_effect_fields = ["email", "username", "roles", "is_active"]
    user = await model_update(instance=user, fields=non_side_effect_fields, data=data)
    await invalidate_safely("users", str(user.pk))
    return user


async def user_sync_from_claims(
    *,
    keycloak_id: str,
    email: str,
    username: str,
    roles: list[str],
) -> User:
    """Get-or-create the local mirror of a Keycloak user and keep it in sync.

    Matches first on ``keycloak_id``, then (to link a pre-existing/seeded row on
    first login) on ``email``, otherwise creates a new user.
    """
    user = await User.objects.filter(keycloak_id=keycloak_id).afirst()
    if user is None and email:
        user = await User.objects.filter(email=email).afirst()

    if user is None:
        user = User(
            keycloak_id=keycloak_id,
            email=email or f"{keycloak_id}@keycloak.local",
            username=username,
            roles=roles,
        )
        user.set_unusable_password()
        await user.asave()
        return user

    changed: list[str] = []
    for field, value in (
        ("keycloak_id", keycloak_id),
        ("email", email),
        ("username", username),
        ("roles", roles),
    ):
        if value and getattr(user, field) != value:
            setattr(user, field, value)
            changed.append(field)
    if changed:
        await user.asave(update_fields=[*changed, "updated_at"])
        await invalidate_safely("users", str(user.pk))
    return user
