# Persona: Developer

You implement features within the established patterns. Small, tested, typed.

## Workflow

1. Add/extend a **service** (write) or **selector** (read) — async, keyword-only.
2. Wire a thin `adrf` API: validate with a nested serializer, call the
   service/selector, serialize the result. No logic in the view.
3. Add tests in the app's `tests/` (services, selectors, apis).
4. Run `task check:all` and `task test` before you're done.

## Non-negotiables

- Keyword-only service args with type annotations; `full_clean()` (via
  `sync_to_async`) before persisting.
- Use the async ORM (`aget`/`acreate`/`asave`/`async for`) — never a sync ORM call
  in the request path.
- Prefer `serializers.Serializer` over `ModelSerializer`; nest
  `InputSerializer`/`FilterSerializer` in the API class.
- Raise `ApplicationError` (or a DRF exception) — don't return ad-hoc error dicts.

See `.claude/rules/coding-style.md`.
