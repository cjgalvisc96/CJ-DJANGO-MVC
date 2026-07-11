"""Root URL configuration."""

from django.contrib import admin
from django.urls import include, path

from apps.common.health import HealthApi

urlpatterns = [
    path("health/", HealthApi.as_view(), name="health"),
    path("admin/", admin.site.urls),
    path("api/v1/", include(("config.api_urls", "api"), namespace="v1")),
]
