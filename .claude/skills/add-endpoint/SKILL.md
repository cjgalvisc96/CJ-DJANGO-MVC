---
name: add-endpoint
description: Add a new API endpoint following the project's async Styleguide layout (service/selector → thin adrf API → tests). Use when adding a CRUD operation or query endpoint to an existing app.
---

# Add an endpoint

Follow the read/write split and keep the view thin.

## Steps

1. **Selector or service**
   - Read → `apps/<app>/selectors/<entity>.py`, async, keyword-only, no writes.
   - Write → `apps/<app>/services/<entity>.py`, async, `full_clean` (via
     `sync_to_async`) before `asave`; reuse `common.services.model_update`.
   - Re-export the new function from the package `__init__.py`.

2. **API** in `apps/<app>/apis.py`
   - New `adrf.views.APIView` subclass with async `get`/`post`.
   - Nested `InputSerializer` / `FilterSerializer` (use `Serializer`, not
     `ModelSerializer`); validate then call the service/selector; serialize output.
   - Gate with `permission_classes = [HasRole(Role.X)]` if role-restricted.
   - Annotate with `@extend_schema(operation_id=..., responses=...)` so it shows up correctly in
     Swagger (`/api/docs/`).
   - Cached read? Wrap the producer in `apps.common.cache.cached(...)` (see `UserDetailApi`) and
     call `invalidate_safely(...)` from the services that mutate it.

3. **URL** in `apps/<app>/urls.py`.

4. **Tests** in `apps/<app>/tests/`
   - `test_services.py` / `test_selectors.py` for logic (async, `django_db`).
   - `test_apis.py` for status codes incl. 401 and RBAC (200/403) via the dev-bypass headers
     (`X-Dev-Sub`, `X-Dev-Roles`, optional `X-Dev-Email` — see `apps/users/tests/test_apis.py`).

5. **Docs**: if the endpoint is user-facing, mention it in the relevant `docs/` page.

6. **Verify**: run `/quality-gate` (at minimum `task check:all && task test:coverage`).

## Guardrails

- No business logic or ORM access in the view.
- No sync ORM calls in the async path.
- Don't import another feature app (import-linter will fail) — go through `common`.
- New domain rather than a new operation? Use the `add-app` skill first.
