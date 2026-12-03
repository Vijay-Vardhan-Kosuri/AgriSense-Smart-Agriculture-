"""Custom rate throttles for authentication endpoints."""

from rest_framework.throttling import SimpleRateThrottle


class LoginRateThrottle(SimpleRateThrottle):
    scope = "login"

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        email = ""
        if isinstance(request.data, dict):
            email = str(request.data.get("email", "")).lower().strip()
        return self.cache_format % {"scope": self.scope, "ident": f"{ident}:{email}"}
