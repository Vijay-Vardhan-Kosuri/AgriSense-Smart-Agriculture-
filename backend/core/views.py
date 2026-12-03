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


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        log_audit_event(
            request,
            action="LOGOUT",
            resource_type="Auth",
            resource_id=str(request.user.id),
        )
        return Response({"detail": "Logged out successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = str(request.data.get("email", "")).lower().strip()
        user = User.objects.filter(email=email, is_active=True).first()
        reset_preview_token = None
        if user:
            token_obj = PasswordResetToken.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(hours=1),
            )
            send_mail(
                subject="AgriSense Intelligence Password Reset",
                message=f"Use this password reset token within 1 hour: {token_obj.token}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            log_audit_event(
                request,
                action="PASSWORD_RESET_REQUESTED",
                resource_type="User",
                resource_id=str(user.id),
                actor=user,
            )
            if settings.DEBUG:
                reset_preview_token = str(token_obj.token)

        payload = {"detail": "If an active account exists for this email, reset instructions have been issued."}
        if reset_preview_token:
            payload["dev_reset_token"] = reset_preview_token
        return Response(payload)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token_val = request.data.get("token")
        new_password = request.data.get("new_password", "")
        if not token_val or len(new_password) < 8:
            return Response(
                {"detail": "Valid reset token and a password of at least 8 characters are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token_obj = PasswordResetToken.objects.filter(token=token_val).select_related("user").first()
        if not token_obj or not token_obj.is_valid():
            return Response({"detail": "Reset token is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)

        user = token_obj.user
        user.set_password(new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save()

        token_obj.used = True
        token_obj.save(update_fields=["used"])
        log_audit_event(
            request,
            action="PASSWORD_RESET_COMPLETED",
            resource_type="User",
            resource_id=str(user.id),
            actor=user,
        )
        return Response({"detail": "Password has been reset successfully."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSummarySerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_audit_event(
            request,
            action="PROFILE_UPDATED",
            resource_type="User",
            resource_id=str(request.user.id),
        )
        return Response(UserSummarySerializer(request.user).data)


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN)]

    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def set_permissions(self, request, pk=None):
        role = self.get_object()
        perm_codes = request.data.get("permission_codes", [])
        if not isinstance(perm_codes, list):
            return Response({"detail": "permission_codes must be a list."}, status=400)
        perms = Permission.objects.filter(code__in=perm_codes)
        RolePermission.objects.filter(role=role).delete()
        RolePermission.objects.bulk_create([RolePermission(role=role, permission=p) for p in perms])
        log_audit_event(
            request,
            action="ROLE_PERMISSIONS_UPDATED",
            resource_type="Role",
            resource_id=role.code,
            details={"permission_codes": perm_codes},
        )
        return Response(RoleSerializer(role).data)


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsSuperAdmin]
