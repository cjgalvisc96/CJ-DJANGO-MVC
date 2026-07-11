"""Tests for users read-side selectors (async, hit the DB)."""

import pytest

from apps.users.selectors import user_get, user_list
from apps.users.services import user_create


@pytest.mark.django_db(transaction=True)
async def test_user_get_found_and_missing() -> None:
    user = await user_create(email="a@example.com", username="a")
    assert (await user_get(user_id=str(user.pk))) is not None
    assert (await user_get(user_id="00000000-0000-0000-0000-000000000000")) is None


@pytest.mark.django_db(transaction=True)
async def test_user_list_search_and_role_filter() -> None:
    await user_create(email="alice@example.com", username="alice", roles=["admin"])
    await user_create(email="bob@example.com", username="bob", roles=["member"])

    all_page = await user_list()
    assert all_page.total == 2

    search_page = await user_list(search="alice")
    assert search_page.total == 1
    assert search_page.items[0].email == "alice@example.com"

    admin_page = await user_list(role="admin")
    assert admin_page.total == 1


@pytest.mark.django_db(transaction=True)
async def test_user_list_pagination() -> None:
    for i in range(5):
        await user_create(email=f"u{i}@example.com", username=f"u{i}")
    page = await user_list(limit=2, offset=0)
    assert page.total == 5
    assert len(page.items) == 2
    assert page.limit == 2
