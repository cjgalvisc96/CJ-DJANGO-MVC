---
name: add-app
description: Add a new feature app (bounded module) to the modular monolith — flat Styleguide layout, settings/URL registration, import-linter contracts, migrations, and tests. Use when a capability is a genuinely separate domain, not an extension of an existing app.
---

# Add a feature app

A feature app is a peer of `apps/users`: it owns its models, services, selectors, and APIs, and
shares code with other apps **only** through `apps/common`. Follow `.harness/rules/architecture.md`.

## When NOT to use this

- The capability belongs to an existing app → add an endpoint instead (`add-endpoint` skill).
- The code is cross-cutting (cache, middleware, pagination…) → it belongs in `apps/common`.
- A new app is justified only by a genuinely separate domain — don't create one speculatively.

## Steps

1. **Scaffold** `apps/<app>/` mirroring `apps/users`:

   ```
   apps/<app>/
     __init__.py
     apps.py            # <App>Config: name = "apps.<app>", label = "<app>"
     models.py          # extend apps.common.models.BaseModel (UUID pk, timestamps, soft delete)
     services/__init__.py   # re-export public write functions
     selectors/__init__.py  # re-export public read functions
     apis.py  urls.py
     migrations/__init__.py
     tests/__init__.py
   ```

2. **Register the app** — append `"apps.<app>"` to the `# Local` block of `INSTALLED_APPS` in
   `config/settings/base.py`.

3. **Mount the routes** — in `config/api_urls.py`:

   ```python
   path("<app>/", include(("apps.<app>.urls", "<app>"), namespace="<app>")),
   ```

4. **Extend the import-linter contracts** in `pyproject.toml` (Architect sign-off). Every contract
   lists modules explicitly, so a new app is unguarded until added:
   - independence contract → add `"apps.<app>"` to `modules`
     (`modules = ["apps.users", "apps.<app>"]`);
   - "The shared kernel must not import feature apps" → add `apps.<app>` to `forbidden_modules`;
   - "Models must not import services/apis" → add `apps.<app>.models` to `source_modules` and
     `apps.<app>.services` / `apps.<app>.apis` to `forbidden_modules`;
   - "Selectors must not import services" → add `apps.<app>.selectors` to `source_modules` and
     `apps.<app>.services` to `forbidden_modules`.

5. **Models + migration** — `task makemigrations -- <app>`, review the generated file, then
   `task migrate` (the compose `migrate` service runs it on `task docker:up`).

6. **Endpoints** — add each operation with the `add-endpoint` skill (selector/service → thin
   `adrf` API → URL → tests), gating with `HasRole` / `HasAnyRole`.

7. **Caching (only if needed)** — use a new namespace and add it to `CACHE_NAMESPACES` (default in
   `config/settings/base.py` and in `.env.example`); `RedisCache` rejects unknown namespaces.

8. **Admin (optional)** — `admin.py` registrations only load when `ADMIN_ENABLED` is true.

9. **Docs** — describe the app in `docs/architecture.md` (and the README layout tree).

## Verify

```bash
task check:architecture   # new app covered by all four contracts
task check:all            # every gate, tests included; mypy already covers apps/
task test:coverage        # ≥97% — coverage source is apps/, so the new app counts immediately
```

## Guardrails

- No imports between feature apps (`apps.users` ↔ `apps.<app>`) — import-linter fails the build.
- Don't loosen or skip a contract to get the new app green.
