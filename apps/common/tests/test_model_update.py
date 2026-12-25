"""Tests for the generic model_update service."""

import pytest
from django.core.exceptions import ValidationError

from apps.common.services import model_update
from apps.users.models import User


@pytest.mark.django_db(transaction=True)
async def test_model_update_noop_when_unchanged() -> None:
    user = await User.objects.acreate(email="a@example.com", username="a")
    result, has_updated = await model_update(
        instance=user, fields=["username"], data={"username": "a"}
    )
    assert has_updated is False
    assert result.username == "a"


@pytest.mark.django_db(transaction=True)
async def test_model_update_ignores_unlisted_fields() -> None:
    user = await User.objects.acreate(email="a@example.com", username="a")
    result, has_updated = await model_update(
        instance=user, fields=["username"], data={"email": "hacked@example.com"}
    )
    assert has_updated is False
    await result.arefresh_from_db()
    assert result.email == "a@example.com"  # email not in allowed fields


@pytest.mark.django_db(transaction=True)
async def test_model_update_persists_and_bumps_updated_at() -> None:
    user = await User.objects.acreate(email="a@example.com", username="a", password="!")
    before = user.updated_at
    result, has_updated = await model_update(
        instance=user, fields=["username"], data={"username": "b"}
    )
    assert has_updated is True
    await result.arefresh_from_db()
    assert result.username == "b"
    assert result.updated_at > before


@pytest.mark.django_db(transaction=True)
async def test_model_update_validates_before_saving() -> None:
    user = await User.objects.acreate(email="a@example.com", password="!")
    with pytest.raises(ValidationError):
        await model_update(instance=user, fields=["email"], data={"email": "not-an-email"})
    await user.arefresh_from_db()
    assert user.email == "a@example.com"
