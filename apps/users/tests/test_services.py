"""Tests for users write-side services (async, hit the DB)."""

from io import StringIO

import pytest
from asgiref.sync import async_to_sync
from django.core.management import call_command
from rest_framework.exceptions import AuthenticationFailed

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
        keycloak_id="kc-1",
        email="a@example.com",
        username="a",
        roles=["member"],
        email_verified=True,
    )
    again = await user_sync_from_claims(
        keycloak_id="kc-1",
        email="a@example.com",
        username="alice",
        roles=["admin"],
        email_verified=True,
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


@pytest.mark.django_db(transaction=True)
async def test_user_sync_clears_revoked_roles_but_keeps_absent_claims() -> None:
    await user_create(email="a@example.com", username="a", keycloak_id="kc-1", roles=["admin"])
    synced = await user_sync_from_claims(
        keycloak_id="kc-1", email="", username="", roles=[], email_verified=False
    )
    await synced.arefresh_from_db()
    assert synced.roles == []
    assert synced.email == "a@example.com"
    assert synced.username == "a"


@pytest.mark.django_db(transaction=True)
def test_seed_demo_is_idempotent_and_rows_link_on_first_login() -> None:
    call_command("seed_demo", stdout=StringIO())
    call_command("seed_demo", stdout=StringIO())
    assert User.objects.count() == 2

    linked = async_to_sync(user_sync_from_claims)(
        keycloak_id="kc-admin",
        email="admin@example.com",
        username="admin",
        roles=["admin"],
        email_verified=True,
    )
    assert User.objects.count() == 2
    assert linked.keycloak_id == "kc-admin"
    assert linked.has_usable_password() is False


@pytest.mark.django_db(transaction=True)
async def test_user_sync_refuses_to_link_an_unverified_email() -> None:
    victim = await user_create(email="victim@example.com", keycloak_id="kc-victim")
    with pytest.raises(AuthenticationFailed, match="Verify your email"):
        await user_sync_from_claims(
            keycloak_id="kc-attacker",
            email="victim@example.com",
            username="attacker",
            roles=[],
            email_verified=False,
        )
    await victim.arefresh_from_db()
    assert victim.keycloak_id == "kc-victim"
    assert await User.objects.acount() == 1


@pytest.mark.django_db(transaction=True)
async def test_user_sync_stores_the_email_only_once_verified() -> None:
    claims = {"keycloak_id": "kc-1", "email": "a@example.com", "username": "a", "roles": []}
    created = await user_sync_from_claims(**claims, email_verified=False)
    assert created.email == "kc-1@keycloak.local"
    unchanged = await user_sync_from_claims(**claims, email_verified=False)
    assert unchanged.email == "kc-1@keycloak.local"
    verified = await user_sync_from_claims(**claims, email_verified=True)
    assert verified.pk == created.pk
    assert verified.email == "a@example.com"
