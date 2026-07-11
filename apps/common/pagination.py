"""Limit/offset pagination helpers for async selectors (Styleguide pattern)."""

from dataclasses import dataclass

from django.db.models import Model, QuerySet

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@dataclass(frozen=True)
class Page[T]:
    items: list[T]
    total: int
    limit: int
    offset: int


async def paginate[T: Model](*, queryset: QuerySet[T], limit: int, offset: int) -> Page[T]:
    """Apply limit/offset to a queryset asynchronously and return a ``Page``."""
    limit = max(1, min(limit or DEFAULT_LIMIT, MAX_LIMIT))
    offset = max(0, offset)
    total = await queryset.acount()
    items = [obj async for obj in queryset[offset : offset + limit]]
    return Page(items=items, total=total, limit=limit, offset=offset)
