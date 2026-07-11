"""Cover KeycloakClaims.has_role and the keycloak_id selector."""

import pytest

from apps.users.auth.claims import KeycloakClaims
from apps.users.selectors import user_get_by_keycloak_id
from apps.users.services import user_create


def test_claims_has_role() -> None:
    claims = KeycloakClaims(sub="s", email="e@x.com", username="u", roles=frozenset({"admin"}))
    assert claims.has_role("admin") is True
    assert claims.has_role("member") is False


@pytest.mark.django_db(transaction=True)
async def test_user_get_by_keycloak_id() -> None:
    await user_create(email="a@example.com", username="a", keycloak_id="kc-42")
    found = await user_get_by_keycloak_id(keycloak_id="kc-42")
    assert found is not None
    assert found.email == "a@example.com"
    assert (await user_get_by_keycloak_id(keycloak_id="nope")) is None
