"""Async JWKS fetching with a Redis-backed cache (namespace ``auth``)."""

import json
from typing import Any

import httpx
from django.conf import settings

from apps.common.cache import get_cache

_JWKS_KEY = "jwks"


def _certs_url() -> str:
    kc = settings.KEYCLOAK
    return f"{kc['SERVER_URL']}/realms/{kc['REALM']}/protocol/openid-connect/certs"


async def get_jwks(*, force_refresh: bool = False) -> dict[str, Any]:
    """Return the realm JWKS document, cached in Redis for ``KEYCLOAK['JWKS_TTL']``."""
    cache = get_cache()
    if not force_refresh:
        cached_raw = await cache.get("auth", _JWKS_KEY)
        if cached_raw is not None:
            return json.loads(cached_raw)

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(_certs_url())
        response.raise_for_status()
        jwks: dict[str, Any] = response.json()

    await cache.set("auth", _JWKS_KEY, json.dumps(jwks), ttl=settings.KEYCLOAK["JWKS_TTL"])
    return jwks
