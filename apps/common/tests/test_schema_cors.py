"""Smoke tests for the OpenAPI schema endpoints and CORS headers."""

import pytest
from django.test import AsyncClient, override_settings


@pytest.fixture
def client() -> AsyncClient:
    return AsyncClient()


@pytest.mark.django_db(transaction=True)
async def test_openapi_schema_is_public(client: AsyncClient) -> None:
    response = await client.get("/api/schema/")
    assert response.status_code == 200
    body = response.content.decode()
    assert "openapi" in body
    assert "users_me" in body  # our operation ids are present


@pytest.mark.django_db(transaction=True)
async def test_swagger_ui_served(client: AsyncClient) -> None:
    response = await client.get("/api/docs/")
    assert response.status_code == 200
    assert b"swagger" in response.content.lower()


@override_settings(CORS_ALLOWED_ORIGINS=["https://frontend.example.com"])
@pytest.mark.django_db(transaction=True)
async def test_cors_header_for_allowed_origin(client: AsyncClient) -> None:
    response = await client.get("/health/", headers={"Origin": "https://frontend.example.com"})
    assert response["Access-Control-Allow-Origin"] == "https://frontend.example.com"


@pytest.mark.django_db(transaction=True)
async def test_no_cors_header_for_unknown_origin(client: AsyncClient) -> None:
    response = await client.get("/health/", headers={"Origin": "https://evil.example.com"})
    assert "Access-Control-Allow-Origin" not in response
