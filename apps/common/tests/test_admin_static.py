"""Admin + static serving smoke tests (WhiteNoise under ASGI)."""

import pytest
from django.conf import settings
from django.test import AsyncClient


@pytest.fixture
def client() -> AsyncClient:
    return AsyncClient()


@pytest.mark.django_db(transaction=True)
async def test_admin_login_redirect(client: AsyncClient) -> None:
    # ADMIN_ENABLED defaults to true: /admin/ is routed and redirects to login.
    response = await client.get("/admin/")
    assert response.status_code == 302
    assert "/admin/login/" in response["Location"]


@pytest.mark.django_db(transaction=True)
async def test_admin_static_served(client: AsyncClient) -> None:
    # WhiteNoise (finder mode in tests) serves the admin CSS under ASGI —
    # this is what used to 404 under uvicorn without runserver.
    response = await client.get("/static/admin/css/base.css")
    assert response.status_code == 200
    assert "text/css" in response["Content-Type"]


def test_admin_middleware_present_when_enabled() -> None:
    assert settings.ADMIN_ENABLED is True
    assert "django.contrib.sessions.middleware.SessionMiddleware" in settings.MIDDLEWARE
    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE
    assert "whitenoise.middleware.WhiteNoiseMiddleware" in settings.MIDDLEWARE
