"""Audit logging utilities for AgriSense Intelligence."""

from typing import Any
from core.models import AuditLog


def get_client_ip(request) -> str | None:
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    request,
    action: str,
    resource_type: str,
    resource_id: str = "",
    status: str = "SUCCESS",
    details: dict[str, Any] | None = None,
    actor=None,
) -> AuditLog:
    user = actor or (request.user if request and getattr(request.user, "is_authenticated", False) else None)
    return AuditLog.objects.create(
        actor=user,
        actor_email=user.email if user else (details.get("email", "") if details else ""),
        actor_role=user.primary_role if user else "ANONYMOUS",
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        ip_address=get_client_ip(request),
        status=status,
        details=details or {},
    )
