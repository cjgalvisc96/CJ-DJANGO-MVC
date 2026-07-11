"""Aggregated ``/api/v1/`` routes."""

from django.urls import include, path

urlpatterns = [
    path("users/", include(("apps.users.urls", "users"), namespace="users")),
]
