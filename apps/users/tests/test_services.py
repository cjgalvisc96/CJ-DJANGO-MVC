"""Tests for users write-side services (async, hit the DB)."""

import pytest

from apps.users.models import User
from apps.users.services import user_create, user_sync_from_claims, user_update


@pytest.mark.django_db(transaction=True)
async def test_user_create() -> None:
    user = await user_create(email="a@example.com", username="a", roles=["member"])
    assert user.pk is not None
    assert user.email == "a@example.com"
    assert user.has_usable_password() is False


@pytest.mark.django_db(transaction=True)
async def test_user_sync_creates_then_updates() -> None:
    created = await user_sync_from_claims(
        keycloak_id="kc-1", email="a@example.com", username="a", roles=["member"]
    )
    again = await user_sync_from_claims(
        keycloak_id="kc-1", email="a@example.com", username="alice", roles=["admin"]
    )
    assert created.pk == again.pk
    assert await User.objects.acount() == 1
    assert again.username == "alice"
    assert again.roles == ["admin"]


@pytest.mark.django_db(transaction=True)
async def test_user_update_changes_fields() -> None:
    user = await user_create(email="a@example.com", username="a")
    updated = await user_update(user=user, data={"username": "renamed"})
    assert updated.username == "renamed"
    await updated.arefresh_from_db()
    assert updated.username == "renamed"
