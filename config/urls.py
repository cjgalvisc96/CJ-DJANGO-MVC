"""Root URL configuration."""

from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.common.health import HealthApi

urlpatterns = [
    path("health/", HealthApi.as_view(), name="health"),
    path("api/v1/", include(("config.api_urls", "api"), namespace="v1")),
    # OpenAPI schema + interactive docs (public; the endpoints themselves stay gated).
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]

# The admin (and its session/CSRF machinery) is optional — off on Lambda.
if settings.ADMIN_ENABLED:
    from django.contrib import admin

    urlpatterns.append(path("admin/", admin.site.urls))
