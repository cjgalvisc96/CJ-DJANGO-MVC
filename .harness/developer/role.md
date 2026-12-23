# Role: Developer

## Mission

Implement features within the established patterns. Small, tested, typed — passing the quality
gate without loosening it.

## Responsibilities

1. Add/extend a **service** (write) or **selector** (read) — async, keyword-only — and re-export
   it from the package `__init__.py`.
2. Wire a thin `adrf` API: validate with a nested serializer, call the service/selector, serialize
   the result. No logic in the view. Gate with `HasRole(...)` / `HasAnyRole(...)` where needed.
3. Register the route in the app's `urls.py`; add migrations (`task makemigrations`) for model
   changes.
4. Add tests in the app's `tests/` (services, selectors, apis — including RBAC 200/403).
5. Run `task check:all` and `task test:coverage` before handing back.

## Non-negotiables

- Keyword-only service args with type annotations; `full_clean()` (via `sync_to_async`) before
  persisting; reuse `apps.common.services.model_update` for updates.
- Use the async ORM (`aget`/`acreate`/`asave`/`async for`) — never a sync ORM call in the request
  path.
- Prefer `serializers.Serializer` over `ModelSerializer`; nest `InputSerializer`/`FilterSerializer`
  in the API class.
- Raise `ApplicationError` (or a DRF exception) — don't return ad-hoc error dicts.
- Cached reads go through `apps.common.cache.cached(...)`; the matching writes invalidate with
  `invalidate_safely(...)`.

## Inputs

- A task from the Lead with acceptance criteria.
- `.harness/rules/` and `.harness/skills/` (`add-endpoint`, `add-app`).

## Outputs

- Diffs that pass `task check:all` and `task test:coverage`.
- A short note to the Lead describing what changed and any decision surfaced for the Architect.

## Boundaries — the Developer must NOT

- Import another feature app — shared code goes in `apps.common`.
- Edit `[tool.importlinter]` contracts to make a violation pass — that is the Architect's call.
- Put business logic in `apis.py`, models, serializers, or signals.
- Lower `fail_under`, add `# pragma: no cover` to dodge the gate, or relax ruff/mypy config.
- Weaken auth: never enable `KEYCLOAK_DEV_BYPASS` outside `local`/`test` settings.

## Hand-offs

- Boundary or contract questions → Architect.
- New settings, env vars, compose services, or infra → DevOps.
- Logging/metrics/health changes → SRE.

See `.harness/rules/coding-style.md`.
