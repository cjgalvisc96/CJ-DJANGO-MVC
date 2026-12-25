# Auth & RBAC (Keycloak)

Authentication is OIDC bearer tokens issued by **Keycloak**; authorization is
role-based, reading roles from the verified token.

## Flow

1. Client sends `Authorization: Bearer <jwt>`.
2. `KeycloakAuthentication` (`apps/users/auth/keycloak.py`) fetches the realm
   **JWKS** (cached in Redis under the `auth` namespace) and verifies the token
   (RS256, issuer, audience/`azp`, expiry).
3. Claims → `KeycloakClaims(sub, email, username, email_verified, roles)`. Roles come from
   `realm_access.roles` (+ `resource_access.<client>.roles`).
4. `user_sync_from_claims` get-or-creates the local `User` (mirror keyed by
   `keycloak_id`), linking a pre-existing/seeded row by email on first login.
   Only a **verified** email (`email_verified` claim) is linked or stored: with an unverified
   one, an address that already belongs to a user returns **401**, and a new user gets the
   placeholder `<sub>@keycloak.local` until they verify it.
   A user who is deactivated (`is_active`) or soft-deleted gets a **401** despite a valid token.
5. The authenticator returns `(user, claims)`, so `request.auth.roles` is
   available to permissions.

!!! note "Why the local mirror"
    Keycloak is the identity source of truth. The local `User` row exists so the
    app can own relations and audit fields. Roles are read from the **token**;
    the `roles` column is a convenience mirror.

## RBAC

`apps/users/auth/permissions.py` provides async permission factories:

```python
class UserListApi(APIView):
    permission_classes = [HasRole(Role.ADMIN)]     # admin only
```

- `HasRole("admin")` — requires a specific role.
- `HasAnyRole("admin", "editor")` — requires any of several.

Roles are read from `request.auth` (the verified `KeycloakClaims`).

## Endpoints

| Method | Path                         | Auth        |
|--------|------------------------------|-------------|
| GET    | `/api/v1/users/me/`          | any user    |
| GET    | `/api/v1/users/`             | `admin`     |
| GET    | `/api/v1/users/<uuid>/`      | `admin`     |

## Dev bypass

When `KEYCLOAK["DEV_BYPASS"]` is on (`local`/`test` settings), send
`X-Dev-Sub` + `X-Dev-Roles` (+ optional `X-Dev-Email`) headers to authenticate
without a live token — used by the test suite and for local exploration.

## Seeded realm

`docker/keycloak/realm-export.json` defines realm `cj-realm`, public client
`cj-django-api` (direct-access grants for password-grant token fetch), realm
roles `admin`/`member`, and two users: `admin@example.com` / `member@example.com`.
