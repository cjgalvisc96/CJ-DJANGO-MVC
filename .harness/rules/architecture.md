# Rule: Architecture

Hard rules, enforced by `import-linter` (`task check:architecture`). Don't weaken a
contract to make a change pass — fix the change.

## Layout

Flat Styleguide layout per app:

```
apps/<app>/  models.py  services/  selectors/  apis.py  urls.py  tests/
```

- `services/` and `selectors/` are **directory packages**; `__init__.py` re-exports
  the public functions.
- Business logic lives in services (writes) and selectors (reads) — never in views,
  models, serializers, or signals.

## Boundaries (import-linter contracts)

- **Feature apps are independent.** `apps.users` must not import another feature
  app. `apps.common` is the only shared kernel, and it never imports a feature app.
- **Models must not import services/apis.** Keep logic out of models.
- **Selectors must not import services.** Reads never trigger writes.

The contracts list modules explicitly (`[tool.importlinter]` in `pyproject.toml`). A **new feature
app must be added to all four** (independence `modules`, shared kernel `forbidden_modules`, models and
selectors `source_modules` / `forbidden_modules`) — otherwise it is silently unguarded. Contract changes are the Architect's
call (see the `add-app` skill).

## Async

Everything is async end-to-end. No sync ORM calls in the request path — use the
async ORM (`aget`/`acreate`/`asave`/`async for`); wrap unavoidable sync APIs
(`full_clean`) in `asgiref.sync.sync_to_async`.

## Presentation purity

APIs are thin: validate input → call service/selector → serialize. Serializers map
DTOs/entities, never ORM models directly. Prefer `Serializer` over `ModelSerializer`.

## Auth & RBAC

- Every API is authenticated by default (`KeycloakAuthentication` + `IsAuthenticated` in
  `REST_FRAMEWORK`); only `/health/` and the OpenAPI schema/Swagger views are public. Don't add
  unauthenticated endpoints casually.
- Roles come from the **verified Keycloak token** (realm + client roles), never from request data.
  Gate with `HasRole(Role.X)` / `HasAnyRole(...)` from `apps/users/auth/permissions.py`.
- The `X-Dev-Sub` / `X-Dev-Roles` header bypass is enabled only in `config/settings/local.py` and
  `config/settings/test.py`; `production.py` forces it off. Keep it that way.

## Shared kernel

Cross-cutting code (base model, cache, middleware, exceptions, logging, health, pagination) lives in
`apps/common`. Put something there only when a second app genuinely needs it — not speculatively.
