# Rule: Coding style

## Services (writes)

- Async, **keyword-only** args, fully type-annotated.
- Validate before persisting: `await sync_to_async(instance.full_clean)()` then
  `await instance.asave(...)`. Reuse `apps.common.services.model_update` for updates.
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
- Nested `InputSerializer` / `FilterSerializer`; validate then delegate.
- `Serializer` over `ModelSerializer`. No business logic in the view.
- Gate with `HasRole(...)` / `HasAnyRole(...)` permission factories.

## Errors

- Raise `ApplicationError(message, extra=...)` or a DRF exception. The project
  exception handler renders a uniform `{"message", "extra"}` body.

## Tooling

- `ruff` (line length 100, PEP 695 type params), `mypy` (django-stubs). Keep
  `task check:all` green.
