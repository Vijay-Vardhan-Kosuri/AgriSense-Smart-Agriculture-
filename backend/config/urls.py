from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from config.openapi import openapi_schema_view, swagger_ui_view


def health_check(request):
    return JsonResponse({
        "status": "ok",
        "service": "AgriSense Intelligence API",
        "database_engine": settings.DATABASES["default"]["ENGINE"],
    })


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health"),
    path("api/schema/", openapi_schema_view, name="openapi-schema"),
    path("api/docs/", swagger_ui_view, name="swagger-ui"),
    path("api/core/", include("core.urls")),
    path("api/agriculture/", include("agriculture.urls")),
    path("api/intelligence/", include("intelligence.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
