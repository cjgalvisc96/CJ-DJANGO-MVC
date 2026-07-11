"""Cover the model_update no-op path (no changed fields -> early return)."""

import pytest

from apps.common.services import model_update
from apps.users.models import User


@pytest.mark.django_db(transaction=True)
async def test_model_update_noop_when_unchanged() -> None:
    user = await User.objects.acreate(email="a@example.com", username="a")
    result = await model_update(instance=user, fields=["username"], data={"username": "a"})
    assert result.username == "a"


@pytest.mark.django_db(transaction=True)
async def test_model_update_ignores_unlisted_fields() -> None:
    user = await User.objects.acreate(email="a@example.com", username="a")
    result = await model_update(
        instance=user, fields=["username"], data={"email": "hacked@example.com"}
    )
    await result.arefresh_from_db()
    assert result.email == "a@example.com"  # email not in allowed fields
