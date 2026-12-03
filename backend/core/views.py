"""
Core REST API Views: Authentication, JWT Lifecycle, RBAC User & Role Management,
Notifications, Advisories, Support Tickets, Audit Logs, and System Configuration.
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from core.audit import log_audit_event
from core.models import (
    Advisory,
    AuditLog,
    Notification,
    PasswordResetToken,
    Permission,
    Role,
    RoleCode,
    RolePermission,
    SupportTicket,
    SystemConfiguration,
    User,
    UserRole,
)
from core.permissions import IsSuperAdmin, require_roles
from core.serializers import (
    AdminCreateUserSerializer,
    AdvisorySerializer,
    AuditLogSerializer,
    NotificationSerializer,
    PermissionSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    RoleSerializer,
    SupportTicketSerializer,
    SystemConfigurationSerializer,
    UserSummarySerializer,
)
from core.throttles import LoginRateThrottle


class RegisterView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create_user(
            email=data["email"],
            password=data["password"],
            full_name=data["full_name"],
            mobile_number=data.get("mobile_number", ""),
            preferred_language=data.get("preferred_language", "en"),
            state=data.get("state", ""),
            district=data.get("district", ""),
            is_active=True,
            is_verified=False,
        )
        farmer_role, _ = Role.objects.get_or_create(
            code=RoleCode.FARMER, defaults={"name": "Farmer", "hierarchy_level": 70}
        )
        UserRole.objects.create(user=user, role=farmer_role)

        # Create FarmerProfile record automatically
        from agriculture.models import FarmerProfile

        FarmerProfile.objects.create(
            user=user,
            state=data.get("state", "") or "Telangana",
            district=data.get("district", "") or "Warangal",
            mandal=data.get("mandal", ""),
            village=data.get("village", ""),
            verification_status="PENDING",
        )

        Notification.objects.create(
            recipient=user,
            title="Welcome to AgriSense Intelligence",
            message="Your farmer account has been created. Add your farm and soil test details to get ML-powered crop intelligence.",
            category="ACCOUNT_VERIFICATION",
            severity="INFO",
            link="/app/farms",
        )

        log_audit_event(
            request,
            action="USER_REGISTERED",
            resource_type="User",
            resource_id=str(user.id),
            actor=user,
            details={"email": user.email, "role": RoleCode.FARMER},
        )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSummarySerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        email = str(request.data.get("email", "")).lower().strip()
        password = str(request.data.get("password", ""))
        if not email or not password:
            return Response(
                {"detail": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(email=email).first()
        if user is None:
            log_audit_event(
                request,
                action="LOGIN_FAILED",
                resource_type="Auth",
                status="FAILED",
                details={"email": email, "reason": "unknown_email"},
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if user.locked_until and timezone.now() < user.locked_until:
            return Response(
                {"detail": "Account temporarily locked due to multiple failed login attempts. Try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        if not user.is_active:
            return Response(
                {"detail": "This account has been deactivated. Contact Platform Administration."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.check_password(password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = timezone.now() + timedelta(minutes=10)
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            log_audit_event(
                request,
                action="LOGIN_FAILED",
                resource_type="Auth",
                resource_id=str(user.id),
                status="FAILED",
                details={"email": email, "attempts": user.failed_login_attempts},
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = timezone.now()
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login"])

        refresh = RefreshToken.for_user(user)
        log_audit_event(
            request,
            action="LOGIN_SUCCESS",
            resource_type="Auth",
            resource_id=str(user.id),
            actor=user,
            details={"role": user.primary_role},
        )
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSummarySerializer(user).data,
            }
        )
