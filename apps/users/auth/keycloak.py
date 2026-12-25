"""Keycloak bearer-token authentication for DRF/adrf.

DRF invokes ``authenticate`` synchronously (adrf runs it inside a ``sync_to_async``
worker thread), so this adapter is a thin sync shell that drives the async
verification + user-sync pipeline via ``async_to_sync``. All real work
(JWKS fetch, cache, ORM) stays async.
"""

import json
from typing import Any, cast

import jwt
from asgiref.sync import async_to_sync
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from jwt import PyJWTError
from jwt.algorithms import RSAAlgorithm
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.request import Request

from apps.users.auth.claims import KeycloakClaims
from apps.users.auth.jwks import get_jwks
from apps.users.models import User
from apps.users.services import user_sync_from_claims


class KeycloakAuthentication(BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request: Request) -> tuple[User, KeycloakClaims] | None:
        claims = self._dev_bypass_claims(request)
        if claims is None:
            token = self._get_token(request)
            if token is None:
                return None
            claims = async_to_sync(self._verify_token)(token)

        user = async_to_sync(user_sync_from_claims)(
            keycloak_id=claims.sub,
            email=claims.email,
            username=claims.username,
            roles=sorted(claims.roles),
            email_verified=claims.email_verified,
        )
        # A valid token is not enough: the local account can be disabled or deleted.
        if not user.is_active or user.is_deleted:
            raise exceptions.AuthenticationFailed("User account is disabled.")
        return user, claims

    def authenticate_header(self, request: Request) -> str:
        realm = settings.KEYCLOAK["REALM"]
        return f'{self.keyword} realm="{realm}"'

    # -- helpers ------------------------------------------------------------- #

    def _get_token(self, request: Request) -> str | None:
        header = get_authorization_header(request).split()
        if not header or header[0].lower() != self.keyword.lower().encode():
            return None
        if len(header) == 1:
            raise exceptions.AuthenticationFailed("Invalid bearer header: no credentials.")
        if len(header) > 2:
            raise exceptions.AuthenticationFailed("Invalid bearer header: token has spaces.")
        return header[1].decode()

    def _dev_bypass_claims(self, request: Request) -> KeycloakClaims | None:
        if not settings.KEYCLOAK["DEV_BYPASS"]:
            return None
        sub = request.META.get("HTTP_X_DEV_SUB")
        if not sub:
            return None
        roles = request.META.get("HTTP_X_DEV_ROLES", "")
        email = request.META.get("HTTP_X_DEV_EMAIL", f"{sub}@dev.local")
        return KeycloakClaims(
            sub=sub,
            email=email,
            username=email.split("@")[0],
            email_verified=True,
            roles=frozenset(r.strip() for r in roles.split(",") if r.strip()),
        )

    async def _verify_token(self, token: str) -> KeycloakClaims:
        kc = settings.KEYCLOAK
        issuer = f"{kc['SERVER_URL']}/realms/{kc['REALM']}"
        try:
            kid = jwt.get_unverified_header(token).get("kid")
        except PyJWTError as exc:
            raise exceptions.AuthenticationFailed("Malformed token.") from exc

        jwk = await self._find_key(kid)
        public_key = cast(RSAPublicKey, RSAAlgorithm.from_jwk(json.dumps(jwk)))
        try:
            payload: dict[str, Any] = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                issuer=issuer,
                options={"verify_aud": False},
            )
        except PyJWTError as exc:
            raise exceptions.AuthenticationFailed(f"Token verification failed: {exc}") from exc

        self._check_audience(payload, kc["CLIENT_ID"])
        return self._to_claims(payload, kc["CLIENT_ID"])

    async def _find_key(self, kid: str | None) -> dict[str, Any]:
        jwks = await get_jwks()
        key = self._match_kid(jwks, kid)
        if key is None:
            # Key rotation: refresh once and retry.
            jwks = await get_jwks(force_refresh=True)
            key = self._match_kid(jwks, kid)
        if key is None:
            raise exceptions.AuthenticationFailed("No matching signing key for token.")
        return key

    @staticmethod
    def _match_kid(jwks: dict[str, Any], kid: str | None) -> dict[str, Any] | None:
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                return key
        return None

    @staticmethod
    def _check_audience(payload: dict[str, Any], client_id: str) -> None:
        aud = payload.get("aud", [])
        aud_set = {aud} if isinstance(aud, str) else set(aud)
        if client_id in aud_set or payload.get("azp") == client_id:
            return
        raise exceptions.AuthenticationFailed("Token audience mismatch.")

    @staticmethod
    def _to_claims(payload: dict[str, Any], client_id: str) -> KeycloakClaims:
        sub = payload.get("sub")
        if not sub:
            raise exceptions.AuthenticationFailed("Token is missing the 'sub' claim.")
        roles: set[str] = set(payload.get("realm_access", {}).get("roles", []))
        resource = payload.get("resource_access", {}).get(client_id, {})
        roles.update(resource.get("roles", []))
        return KeycloakClaims(
            sub=sub,
            email=payload.get("email", ""),
            username=payload.get("preferred_username", ""),
            email_verified=payload.get("email_verified") is True,
            roles=frozenset(roles),
        )


class KeycloakAuthenticationScheme(OpenApiAuthenticationExtension):
    """Documents KeycloakAuthentication as an HTTP bearer scheme in the OpenAPI schema."""

    target_class = "apps.users.auth.keycloak.KeycloakAuthentication"
    name = "bearerAuth"

    def get_security_definition(self, auto_schema: object) -> dict[str, str]:
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
