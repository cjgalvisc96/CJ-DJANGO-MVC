"""Tests for the custom User model + manager + BaseModel behaviour."""

import pytest

from apps.users.models import Role, User


@pytest.mark.django_db(transaction=True)
def test_create_user() -> None:
    user = User.objects.create_user(email="a@example.com", username="a")
    assert user.pk is not None
    assert user.is_staff is False
    assert user.is_superuser is False


@pytest.mark.django_db(transaction=True)
def test_create_superuser() -> None:
    admin = User.objects.create_superuser(email="root@example.com", password="x")
    assert admin.is_staff is True
    assert admin.is_superuser is True


@pytest.mark.django_db(transaction=True)
def test_create_superuser_requires_flags() -> None:
    with pytest.raises(ValueError, match="is_staff=True"):
        User.objects.create_superuser(email="r@example.com", is_staff=False)


@pytest.mark.django_db(transaction=True)
def test_create_user_requires_email() -> None:
    with pytest.raises(ValueError, match="email address"):
        User.objects.create_user(email="", username="x")


@pytest.mark.django_db(transaction=True)
def test_str_and_has_role() -> None:
    user = User.objects.create_user(email="a@example.com", roles=[Role.ADMIN.value])
    assert str(user) == "a@example.com"
    assert user.has_role("admin") is True
    assert user.has_role("member") is False


@pytest.mark.django_db(transaction=True)
def test_soft_delete() -> None:
    user = User.objects.create_user(email="a@example.com")
    user.soft_delete()
    assert user.is_deleted is True
    assert user.deleted_at is not None
