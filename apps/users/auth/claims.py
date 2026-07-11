"""Immutable claims extracted from a verified Keycloak token."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class KeycloakClaims:
    sub: str
    email: str
    username: str
    roles: frozenset[str] = field(default_factory=frozenset)

    def has_role(self, role: str) -> bool:
        return role in self.roles
