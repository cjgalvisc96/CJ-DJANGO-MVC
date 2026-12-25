"""Generic async model-update helper (Styleguide canonical update pattern)."""

from typing import Any

from asgiref.sync import sync_to_async
from django.db.models import Model


async def model_update[ModelT: Model](
    *,
    instance: ModelT,
    fields: list[str],
    data: dict[str, Any],
) -> tuple[ModelT, bool]:
    """Apply ``data`` to the allowed ``fields``, validate, and persist asynchronously.

    Returns ``(instance, has_updated)`` so callers can skip side effects (cache
    invalidation, notifications...) when nothing changed.

    Only keys present in both ``fields`` and ``data`` are applied. Runs
    ``full_clean`` (sync-only) via ``sync_to_async`` before ``asave``.
    """
    changed: list[str] = []
    for field in fields:
        if field in data and getattr(instance, field) != data[field]:
            setattr(instance, field, data[field])
            changed.append(field)

    if not changed:
        return instance, False

    field_names = {f.name for f in instance._meta.get_fields()}
    if "updated_at" in field_names:
        changed.append("updated_at")

    await sync_to_async(instance.full_clean, thread_sensitive=True)()
    await instance.asave(update_fields=changed)
    return instance, True
