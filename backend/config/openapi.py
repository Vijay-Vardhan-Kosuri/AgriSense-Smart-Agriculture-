"""
OpenAPI 3.0.3 Schema & Interactive Swagger UI endpoint for AgriSense Intelligence.
Generates live paths directly from Django URL patterns so documentation is always in sync.
"""

from django.http import HttpResponse, JsonResponse
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny


def _collect_paths(patterns, prefix=""):
    paths = {}
    for entry in patterns:
        if isinstance(entry, URLResolver):
            sub_prefix = prefix + str(entry.pattern)
            paths.update(_collect_paths(entry.url_patterns, sub_prefix))
        elif isinstance(entry, URLPattern):
            raw = "/" + (prefix + str(entry.pattern)).lstrip("/")
            if not raw.startswith("/api/"):
                continue
            # Convert Django path converters to OpenAPI braces
            clean = raw.replace("<int:", "{").replace("<str:", "{").replace("<uuid:", "{").replace(">", "}")
            clean = clean.replace("^", "").replace("$", "")
            view_name = entry.name or getattr(entry.callback, "__name__", "endpoint")
            tag = clean.split("/")[2].capitalize() if len(clean.split("/")) > 2 else "Platform"
            paths.setdefault(clean, {})
            paths[clean]["get"] = {
                "tags": [tag],
                "summary": view_name.replace("-", " ").replace("_", " ").title(),
                "responses": {"200": {"description": "Successful response"}},
            }
    return paths


@api_view(["GET"])
@permission_classes([AllowAny])
def openapi_schema_view(request):
    resolver = get_resolver()
    paths = _collect_paths(resolver.url_patterns)
    schema = {
        "openapi": "3.0.3",
        "info": {
            "title": "AgriSense Intelligence REST API",
            "version": "1.0.0",
            "description": (
                "Production-oriented Smart Agriculture & Crop Intelligence Platform API "
                "with 7-Role RBAC, Farmer/Farm Management, Soil & Weather Intelligence, "
                "ML Crop Recommendation, Yield Prediction, CV Plant Disease Detection, "
                "Smart Irrigation, and Mandi Market Forecasting."
            ),
        },
        "servers": [{"url": request.build_absolute_uri("/").rstrip("/")}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                }
            }
        },
        "security": [{"BearerAuth": []}],
        "paths": paths,
    }
    return JsonResponse(schema)


@api_view(["GET"])
@permission_classes([AllowAny])
def swagger_ui_view(request):
    schema_url = request.build_absolute_uri("/api/schema/")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>AgriSense Intelligence API Docs</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
  <style>
    body {{ margin: 0; background: #FAF8F5; font-family: system-ui, sans-serif; }}
    .topbar-banner {{ background: #14452F; color: #fff; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }}
    .topbar-banner a {{ color: #FDE68A; text-decoration: none; font-weight: 600; }}
  </style>
</head>
<body>
  <div class="topbar-banner">
    <strong>AgriSense Intelligence — OpenAPI 3.0 Documentation</strong>
    <a href="/api/schema/" target="_blank">Download OpenAPI JSON</a>
  </div>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function() {{
      if (window.SwaggerUIBundle) {{
        SwaggerUIBundle({{ url: "{schema_url}", dom_id: "#swagger-ui" }});
      }} else {{
        document.getElementById("swagger-ui").innerHTML =
          "<p style='padding:24px'>Offline mode: inspect raw OpenAPI JSON at <a href='{schema_url}'>{schema_url}</a>.</p>";
      }}
    }};
  </script>
</body>
</html>"""
    return HttpResponse(html)
