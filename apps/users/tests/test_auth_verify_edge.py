"""Edge-case coverage for token verification and claim extraction."""

import pytest
from django.test import RequestFactory
from rest_framework.exceptions import AuthenticationFailed

from apps.users.auth.keycloak import KeycloakAuthentication


async def test_verify_token_malformed_header() -> None:
    with pytest.raises(AuthenticationFailed, match="Malformed token"):
        await KeycloakAuthentication()._verify_token("not-a-jwt")


def test_to_claims_missing_sub_raises() -> None:
    with pytest.raises(AuthenticationFailed, match="missing the 'sub'"):
        KeycloakAuthentication._to_claims({"email": "e@x.com"}, "cj-django-api")


def test_dev_bypass_without_roles_yields_empty_set() -> None:
    request = RequestFactory().get("/", HTTP_X_DEV_SUB="kc-1")
    claims = KeycloakAuthentication()._dev_bypass_claims(request)
    assert claims is not None
    assert claims.sub == "kc-1"
    assert claims.roles == frozenset()
    assert claims.email == "kc-1@dev.local"
