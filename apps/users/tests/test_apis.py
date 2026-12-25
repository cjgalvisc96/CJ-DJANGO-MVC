"""End-to-end API tests driving the async views via the dev-bypass auth path.

Test settings enable ``KEYCLOAK['DEV_BYPASS']`` so requests authenticate via
``X-Dev-Sub`` / ``X-Dev-Roles`` headers without a live Keycloak.
"""

import pytest
from django.test import AsyncClient

from apps.users.models import User
from apps.users.services import user_create, user_update

MEMBER = {"X-Dev-Sub": "kc-member", "X-Dev-Roles": "member", "X-Dev-Email": "m@example.com"}
ADMIN = {"X-Dev-Sub": "kc-admin", "X-Dev-Roles": "admin", "X-Dev-Email": "a@example.com"}


@pytest.fixture
def client() -> AsyncClient:
    return AsyncClient()


@pytest.mark.django_db(transaction=True)
async def test_me_returns_synced_user(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users/me/", headers=MEMBER)
    assert response.status_code == 200
    assert response.json()["email"] == "m@example.com"


@pytest.mark.django_db(transaction=True)
async def test_unauthenticated_is_401(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users/me/")
    assert response.status_code == 401


@pytest.mark.django_db(transaction=True)
async def test_list_forbidden_for_member(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users/", headers=MEMBER)
    assert response.status_code == 403


@pytest.mark.django_db(transaction=True)
async def test_list_allowed_for_admin(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users/", headers=ADMIN)
    assert response.status_code == 200
    body = response.json()
    assert [item["email"] for item in body.pop("items")] == ["a@example.com"]
    assert body == {"total": 1, "limit": 20, "offset": 0}


@pytest.mark.django_db(transaction=True)
async def test_list_applies_filters_and_rejects_invalid_ones(client: AsyncClient) -> None:
    await user_create(email="target@example.com", username="target", roles=["member"])

    ok = await client.get("/api/v1/users/?search=target&role=member&limit=5", headers=ADMIN)
    assert [item["email"] for item in ok.json()["items"]] == ["target@example.com"]
    assert ok.json()["limit"] == 5

    invalid = await client.get("/api/v1/users/?limit=101", headers=ADMIN)
    assert invalid.status_code == 400
    assert "limit" in invalid.json()["extra"]["fields"]


@pytest.mark.django_db(transaction=True)
async def test_detail_admin_found_and_missing(client: AsyncClient) -> None:
    user = await user_create(email="target@example.com", username="target")

    ok = await client.get(f"/api/v1/users/{user.pk}/", headers=ADMIN)
    assert ok.status_code == 200
    assert ok.json()["email"] == "target@example.com"

    missing = await client.get("/api/v1/users/00000000-0000-0000-0000-000000000000/", headers=ADMIN)
    assert missing.status_code == 404
    assert "message" in missing.json()


@pytest.mark.django_db(transaction=True)
async def test_deactivated_user_is_401_even_with_valid_credentials(client: AsyncClient) -> None:
    user = await user_create(email="m@example.com", keycloak_id="kc-member")
    await user_update(user=user, data={"is_active": False})
    response = await client.get("/api/v1/users/me/", headers=MEMBER)
    assert response.status_code == 401
    assert response.json() == {"message": "User account is disabled.", "extra": {}}


@pytest.mark.django_db(transaction=True)
async def test_soft_deleted_user_is_401(client: AsyncClient) -> None:
    user = await user_create(email="m@example.com", keycloak_id="kc-member")
    user.soft_delete()
    await user.asave()
    response = await client.get("/api/v1/users/me/", headers=MEMBER)
    assert response.status_code == 401
    assert await User.objects.acount() == 1  # no replacement account is created
