"""Tests for the RBAC permission classes."""

from types import SimpleNamespace

from apps.users.auth.claims import KeycloakClaims
from apps.users.auth.permissions import HasAnyRole, HasRole


def _request(*roles: str) -> SimpleNamespace:
    claims = KeycloakClaims(sub="s", email="e@x.com", username="u", roles=frozenset(roles))
    return SimpleNamespace(auth=claims)


async def test_has_role_grants_when_role_present() -> None:
    perm = HasRole("admin")()
    assert await perm.has_permission(_request("admin"), None) is True


async def test_has_role_denies_when_role_absent() -> None:
    perm = HasRole("admin")()
    assert await perm.has_permission(_request("member"), None) is False


async def test_has_any_role() -> None:
    perm = HasAnyRole("admin", "editor")()
    assert await perm.has_permission(_request("editor"), None) is True
    assert await perm.has_permission(_request("member"), None) is False


async def test_no_claims_means_no_roles() -> None:
    perm = HasRole("admin")()
    request = SimpleNamespace(auth=None)
    assert await perm.has_permission(request, None) is False
