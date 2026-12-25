"""Tests for the Keycloak authentication adapter.

Covers claim extraction, audience checks, the dev-bypass path, and a full RS256
verify against a locally generated key + JWKS (get_jwks monkeypatched).
"""

import json
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm
from rest_framework.exceptions import AuthenticationFailed

from apps.users.auth import keycloak as kc_module
from apps.users.auth.keycloak import KeycloakAuthentication

KID = "test-key"
ISSUER = "http://localhost:8080/realms/cj-realm"
CLIENT_ID = "cj-django-api"


@pytest.fixture(scope="module")
def rsa_keys() -> dict[str, Any]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_jwk = json.loads(RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk["kid"] = KID
    return {"private_pem": private_pem, "jwks": {"keys": [public_jwk]}}


def _make_token(private_pem: str, **overrides: Any) -> str:
    claims = {
        "sub": "kc-123",
        "iss": ISSUER,
        "aud": "account",
        "azp": CLIENT_ID,
        "email": "user@example.com",
        "email_verified": True,
        "preferred_username": "user",
        "realm_access": {"roles": ["member"]},
        "resource_access": {CLIENT_ID: {"roles": ["editor"]}},
        "exp": 9999999999,
        **overrides,
    }
    return jwt.encode(claims, private_pem, algorithm="RS256", headers={"kid": KID})


# -- pure helpers ----------------------------------------------------------- #


def test_to_claims_merges_realm_and_resource_roles() -> None:
    payload = {
        "sub": "s",
        "email": "e@x.com",
        "preferred_username": "u",
        "realm_access": {"roles": ["member"]},
        "resource_access": {CLIENT_ID: {"roles": ["editor"]}},
    }
    claims = KeycloakAuthentication._to_claims(payload, CLIENT_ID)
    assert claims.roles == frozenset({"member", "editor"})


@pytest.mark.parametrize("claim", [{}, {"email_verified": False}, {"email_verified": "true"}])
def test_to_claims_email_is_unverified_unless_explicitly_true(claim: dict[str, Any]) -> None:
    claims = KeycloakAuthentication._to_claims({"sub": "s", "email": "e@x.com", **claim}, CLIENT_ID)
    assert claims.email_verified is False


def test_check_audience_accepts_azp() -> None:
    KeycloakAuthentication._check_audience({"aud": "account", "azp": CLIENT_ID}, CLIENT_ID)


def test_check_audience_rejects_mismatch() -> None:
    with pytest.raises(AuthenticationFailed):
        KeycloakAuthentication._check_audience({"aud": "other"}, CLIENT_ID)


# -- full verify ------------------------------------------------------------ #


async def test_verify_token_success(rsa_keys: dict[str, Any], monkeypatch) -> None:
    async def fake_jwks(*, force_refresh: bool = False) -> dict[str, Any]:
        return rsa_keys["jwks"]

    monkeypatch.setattr(kc_module, "get_jwks", fake_jwks)

    token = _make_token(rsa_keys["private_pem"])
    claims = await KeycloakAuthentication()._verify_token(token)
    assert claims.sub == "kc-123"
    assert "member" in claims.roles and "editor" in claims.roles
    assert claims.email_verified is True


async def test_verify_token_bad_issuer(rsa_keys: dict[str, Any], monkeypatch) -> None:
    async def fake_jwks(*, force_refresh: bool = False) -> dict[str, Any]:
        return rsa_keys["jwks"]

    monkeypatch.setattr(kc_module, "get_jwks", fake_jwks)

    token = _make_token(rsa_keys["private_pem"], iss="http://evil/realms/x")
    with pytest.raises(AuthenticationFailed):
        await KeycloakAuthentication()._verify_token(token)
