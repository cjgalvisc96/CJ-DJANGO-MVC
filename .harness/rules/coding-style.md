# Rule: Coding style

## Services (writes)

- Async, **keyword-only** args, fully type-annotated.
- Validate before persisting: `await sync_to_async(instance.full_clean)()` then
  `await instance.asave(...)`. Reuse `apps.common.services.model_update` for updates;
  it returns `(instance, has_updated)` — run side effects only when `has_updated`.
- Services may call other services; return the created/modified object.

```python
async def user_create(*, email: str, username: str = "", roles: list[str] | None = None) -> User:
    user = User(email=email, username=username, roles=roles or [])
    user.set_unusable_password()
    await sync_to_async(user.full_clean)()
    await user.asave()
    return user
```

## Selectors (reads)

- Async, keyword-only, return querysets/objects/`Page`. Never write.
- Use `apps.common.pagination.paginate` for limit/offset.

## APIs

- One `adrf.views.APIView` per operation, async `get`/`post`.
- Name APIs `<Entity><Action>Api` (`UserListApi`, `UserMeApi`).
- Nested `InputSerializer` / `FilterSerializer` / `OutputSerializer`; validate then delegate.
- `Serializer` over `ModelSerializer`. No business logic in the view.
- Gate with `HasRole(...)` / `HasAnyRole(...)` permission factories.

## Errors

- Raise `ApplicationError(message, extra=...)` or a DRF exception. The project
  exception handler renders a uniform `{"message", "extra"}` body.

## Caching

- Read-through via `apps.common.cache.cached(namespace=..., key=..., produce=..., serializer=...)`;
  the namespace must be listed in `CACHE_NAMESPACES`. Writes invalidate with `invalidate_safely`.
- The cache is best-effort and fails open — never rely on it for correctness.

## Tooling

Enforced by `task check:all`; style is checked, not optional.

- `ruff` lint + format (line length 100, PEP 695 type params) — `task fix:linter` autofixes.
- `mypy` with django-stubs/DRF stubs: `disallow_untyped_defs`, so every function is annotated.
- `bandit` SAST over `apps config telemetry`.
- Do not relax `[tool.ruff]`, `[tool.mypy]`, or `[tool.bandit]` config to get green — fix the code.

## Design discipline

- KISS / YAGNI: a function over a class, no abstraction for a hypothetical future need.
  Overengineering is a defect.
- Delete dead code rather than commenting it out.
