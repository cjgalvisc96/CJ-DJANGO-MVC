"""Tests for the KeycloakAuthentication adapter shell (token parsing, dev bypass,
key rotation, and the full sync authenticate() path)."""

import pytest
from django.test import RequestFactory
from rest_framework.exceptions import AuthenticationFailed

from apps.users.auth import keycloak as kc_module
from apps.users.auth.claims import KeycloakClaims
from apps.users.auth.keycloak import KeycloakAuthentication

rf = RequestFactory()


def _req(**meta: str):
    return rf.get("/api/v1/users/me/", **meta)


# -- token extraction ------------------------------------------------------- #


def test_get_token_none_without_header() -> None:
    assert KeycloakAuthentication()._get_token(_req()) is None


def test_get_token_none_for_other_scheme() -> None:
    assert KeycloakAuthentication()._get_token(_req(HTTP_AUTHORIZATION="Basic abc")) is None


def test_get_token_fails_without_credentials() -> None:
    with pytest.raises(AuthenticationFailed):
        KeycloakAuthentication()._get_token(_req(HTTP_AUTHORIZATION="Bearer"))


def test_get_token_fails_with_spaces() -> None:
    with pytest.raises(AuthenticationFailed):
        KeycloakAuthentication()._get_token(_req(HTTP_AUTHORIZATION="Bearer a b"))


def test_get_token_returns_credentials() -> None:
    assert KeycloakAuthentication()._get_token(_req(HTTP_AUTHORIZATION="Bearer tok")) == "tok"


def test_authenticate_header_mentions_realm() -> None:
    header = KeycloakAuthentication().authenticate_header(_req())
    assert "Bearer" in header and "cj-realm" in header


def test_authenticate_returns_none_without_token() -> None:
    # DEV_BYPASS is on in test settings, but no X-Dev-Sub header -> not bypassed.
    assert KeycloakAuthentication().authenticate(_req()) is None


# -- key rotation / matching ------------------------------------------------ #


def test_match_kid_returns_none_when_absent() -> None:
    assert KeycloakAuthentication._match_kid({"keys": [{"kid": "a"}]}, "b") is None


async def test_find_key_refreshes_on_unknown_kid(monkeypatch) -> None:
    calls = {"n": 0}

    async def fake_jwks(*, force_refresh: bool = False):
        calls["n"] += 1
        return {"keys": [{"kid": "new"}]} if force_refresh else {"keys": [{"kid": "old"}]}

    monkeypatch.setattr(kc_module, "get_jwks", fake_jwks)
    key = await KeycloakAuthentication()._find_key("new")
    assert key == {"kid": "new"}
    assert calls["n"] == 2  # initial miss + forced refresh


async def test_find_key_raises_when_never_found(monkeypatch) -> None:
    async def fake_jwks(*, force_refresh: bool = False):
        return {"keys": [{"kid": "x"}]}

    monkeypatch.setattr(kc_module, "get_jwks", fake_jwks)
    with pytest.raises(AuthenticationFailed):
        await KeycloakAuthentication()._find_key("missing")


# -- dev bypass end-to-end (syncs a real user) ------------------------------ #


@pytest.mark.django_db(transaction=True)
def test_authenticate_dev_bypass_syncs_user() -> None:
    request = _req(HTTP_X_DEV_SUB="kc-9", HTTP_X_DEV_ROLES="admin,member")
    result = KeycloakAuthentication().authenticate(request)
    assert result is not None
    user, claims = result
    assert user.keycloak_id == "kc-9"
    assert isinstance(claims, KeycloakClaims)
    assert claims.roles == frozenset({"admin", "member"})


@pytest.mark.django_db(transaction=True)
def test_authenticate_verifies_real_token(monkeypatch) -> None:
    async def fake_verify(self, token):
        return KeycloakClaims(
            sub="kc-x", email="x@e.com", username="x", roles=frozenset({"member"})
        )

    monkeypatch.setattr(KeycloakAuthentication, "_verify_token", fake_verify)
    request = _req(HTTP_AUTHORIZATION="Bearer real.jwt.token")
    result = KeycloakAuthentication().authenticate(request)
    assert result is not None
    user, claims = result
    assert user.keycloak_id == "kc-x"
    assert claims.email == "x@e.com"
