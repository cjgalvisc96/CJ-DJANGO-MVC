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
  app. `apps.common` is the only shared kernel.
- **Models must not import services/apis.** Keep logic out of models.
- **Selectors must not import services.** Reads never trigger writes.

## Async

Everything is async end-to-end. No sync ORM calls in the request path — use the
async ORM (`aget`/`acreate`/`asave`/`async for`); wrap unavoidable sync APIs
(`full_clean`) in `asgiref.sync.sync_to_async`.

## Presentation purity

APIs are thin: validate input → call service/selector → serialize. Serializers map
DTOs/entities, never ORM models directly. Prefer `Serializer` over `ModelSerializer`.
