"""Async write-side operations for users (Styleguide services layer)."""

from typing import Any

from asgiref.sync import sync_to_async
from rest_framework.exceptions import AuthenticationFailed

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
    non_side_effect_fields = ["keycloak_id", "email", "username", "roles", "is_active"]
    user, has_updated = await model_update(instance=user, fields=non_side_effect_fields, data=data)
    if has_updated:
        await invalidate_safely("users", str(user.pk))
    return user


async def user_sync_from_claims(
    *,
    keycloak_id: str,
    email: str,
    username: str,
    roles: list[str],
    email_verified: bool,
) -> User:
    """Get-or-create the local mirror of a Keycloak user and keep it in sync.

    Matches first on ``keycloak_id``, then (to link a pre-existing/seeded row on
    first login) on ``email``, otherwise creates a new user.

    An unverified email proves nothing about who owns it, so it is never linked nor
    stored: otherwise a user could claim someone else's address and share their account.
    """
    user = await User.objects.filter(keycloak_id=keycloak_id).afirst()
    if user is None and email:
        user = await User.objects.filter(email=email).afirst()
        if user is not None and not email_verified:
            raise AuthenticationFailed("Verify your email address to access this account.")

    if not email_verified:
        email = ""

    if user is None:
        return await user_create(
            keycloak_id=keycloak_id,
            email=email or f"{keycloak_id}@keycloak.local",
            username=username,
            roles=roles,
        )

    # Optional claims may be absent from the token: keep the stored value then.
    # Roles always apply, so revoking a user's last role reaches the mirror too.
    data: dict[str, Any] = {"keycloak_id": keycloak_id, "roles": roles}
    if email:
        data["email"] = email
    if username:
        data["username"] = username
    return await user_update(user=user, data=data)
