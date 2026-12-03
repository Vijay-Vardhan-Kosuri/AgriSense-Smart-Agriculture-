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


class UserManagementViewSet(viewsets.ModelViewSet):
    serializer_class = UserSummarySerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN)]
    filterset_fields = ["is_active", "is_verified", "state", "district"]
    search_fields = ["email", "full_name", "mobile_number"]

    def get_queryset(self):
        user = self.request.user
        qs = User.objects.prefetch_related("user_roles__role").all()
        role_filter = self.request.query_params.get("role")
        if role_filter:
            qs = qs.filter(user_roles__role__code=role_filter)
        if user.has_role(RoleCode.SUPER_ADMIN):
            return qs.distinct()
        # PLATFORM_ADMIN cannot view/manipulate SUPER_ADMIN accounts
        return qs.exclude(user_roles__role__code=RoleCode.SUPER_ADMIN).distinct()

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        target_role_code = data["role_code"]

        # Privilege escalation prevention
        if target_role_code in {RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.ML_DATA_ADMIN, RoleCode.MARKET_ANALYST}:
            if not request.user.has_role(RoleCode.SUPER_ADMIN):
                return Response(
                    {"detail": f"Only Super Admin can create accounts with role '{target_role_code}'."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        new_user = User.objects.create_user(
            email=data["email"],
            password=data["password"],
            full_name=data["full_name"],
            mobile_number=data.get("mobile_number", ""),
            preferred_language=data.get("preferred_language", "en"),
            state=data.get("state", ""),
            district=data.get("district", ""),
            is_active=True,
            is_verified=data.get("is_verified", True),
        )
        role_obj = Role.objects.get(code=target_role_code)
        UserRole.objects.create(user=new_user, role=role_obj, assigned_by=request.user)

        if target_role_code == RoleCode.FARMER:
            from agriculture.models import FarmerProfile

            FarmerProfile.objects.get_or_create(
                user=new_user,
                defaults={
                    "state": data.get("state") or "Telangana",
                    "district": data.get("district") or "Warangal",
                },
            )

        log_audit_event(
            request,
            action="USER_CREATED_BY_ADMIN",
            resource_type="User",
            resource_id=str(new_user.id),
            details={"email": new_user.email, "role": target_role_code},
        )
        return Response(UserSummarySerializer(new_user).data, status=status.HTTP_201_CREATED)

    def _guard_target_modification(self, actor: User, target: User) -> Response | None:
        if target.has_role(RoleCode.SUPER_ADMIN) and not actor.has_role(RoleCode.SUPER_ADMIN):
            return Response(
                {"detail": "Platform Admin cannot modify or deactivate Super Admin accounts."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if target.has_role(RoleCode.PLATFORM_ADMIN) and not actor.has_role(RoleCode.SUPER_ADMIN) and actor != target:
            return Response(
                {"detail": "Only Super Admin can modify Platform Admin accounts."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None

    def partial_update(self, request, *args, **kwargs):
        target = self.get_object()
        guard = self._guard_target_modification(request.user, target)
        if guard:
            return guard
        allowed = {"full_name", "mobile_number", "preferred_language", "state", "district", "is_active", "is_verified"}
        for field in allowed:
            if field in request.data:
                setattr(target, field, request.data[field])
        target.save()
        log_audit_event(
            request,
            action="USER_UPDATED_BY_ADMIN",
            resource_type="User",
            resource_id=str(target.id),
            details={"fields": list(set(request.data.keys()) & allowed)},
        )
        return Response(UserSummarySerializer(target).data)

    @action(detail=True, methods=["post"])
    def assign_role(self, request, pk=None):
        target = self.get_object()
        role_code = request.data.get("role_code")
        if role_code not in RoleCode.values:
            return Response({"detail": "Invalid role_code."}, status=400)

        # Strictly block non-SuperAdmin from assigning SUPER_ADMIN or PLATFORM_ADMIN or touching SUPER_ADMIN
        if target.has_role(RoleCode.SUPER_ADMIN) and not request.user.has_role(RoleCode.SUPER_ADMIN):
            return Response({"detail": "Forbidden: Cannot modify Super Admin roles."}, status=403)
        if role_code in {RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN} and not request.user.has_role(RoleCode.SUPER_ADMIN):
            return Response({"detail": f"Only Super Admin can assign the {role_code} role."}, status=403)

        role_obj = Role.objects.get(code=role_code)
        UserRole.objects.filter(user=target).delete()
        UserRole.objects.create(user=target, role=role_obj, assigned_by=request.user)
        log_audit_event(
            request,
            action="ROLE_ASSIGNED",
            resource_type="User",
            resource_id=str(target.id),
            details={"new_role": role_code},
        )
        return Response(UserSummarySerializer(target).data)

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        target = self.get_object()
        guard = self._guard_target_modification(request.user, target)
        if guard:
            return guard
        if target == request.user:
            return Response({"detail": "You cannot deactivate your own active session account."}, status=400)
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        log_audit_event(
            request,
            action="USER_STATUS_TOGGLED",
            resource_type="User",
            resource_id=str(target.id),
            details={"is_active": target.is_active},
        )
        return Response(UserSummarySerializer(target).data)


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"marked_read": updated})

    @action(detail=False, methods=["post"], permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN)])
    def broadcast(self, request):
        title = request.data.get("title", "").strip()
        message = request.data.get("message", "").strip()
        target_role = request.data.get("role_code")
        if not title or not message:
            return Response({"detail": "Title and message are required."}, status=400)
        users = User.objects.filter(is_active=True)
        if target_role:
            users = users.filter(user_roles__role__code=target_role)
        notifs = [
            Notification(
                recipient=u,
                title=title,
                message=message,
                category="ANNOUNCEMENT",
                severity=request.data.get("severity", "INFO"),
            )
            for u in users.distinct()
        ]
        Notification.objects.bulk_create(notifs)
        log_audit_event(
            request,
            action="NOTIFICATION_BROADCAST",
            resource_type="Notification",
            details={"recipients": len(notifs), "role_filter": target_role or "ALL"},
        )
        return Response({"sent_count": len(notifs)}, status=201)


class AdvisoryViewSet(viewsets.ModelViewSet):
    serializer_class = AdvisorySerializer
    filterset_fields = ["category", "crop_name", "state", "season", "is_announcement", "is_published"]
    search_fields = ["title", "title_te", "summary", "content", "crop_name"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST)()]

    def get_queryset(self):
        qs = Advisory.objects.select_related("author").all()
        if not self.request.user.is_authenticated or not self.request.user.has_role(
            RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST
        ):
            qs = qs.filter(is_published=True)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save(author=self.request.user)
        log_audit_event(
            self.request,
            action="ADVISORY_CREATED",
            resource_type="Advisory",
            resource_id=str(obj.id),
            details={"title": obj.title, "is_announcement": obj.is_announcement},
        )


class SupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "priority"]
    search_fields = ["subject", "description"]

    def get_queryset(self):
        user = self.request.user
        if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN):
            return SupportTicket.objects.select_related("created_by", "assigned_to").all()
        return SupportTicket.objects.filter(Q(created_by=user) | Q(assigned_to=user))

    def perform_create(self, serializer):
        ticket = serializer.save(created_by=self.request.user)
        log_audit_event(
            self.request,
            action="SUPPORT_TICKET_CREATED",
            resource_type="SupportTicket",
            resource_id=str(ticket.id),
        )

    def partial_update(self, request, *args, **kwargs):
        if not request.user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN):
            return Response({"detail": "Only administrators can update ticket status."}, status=403)
        return super().partial_update(request, *args, **kwargs)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["action", "resource_type", "status", "actor_role"]
    search_fields = ["actor_email", "action", "resource_type", "resource_id"]


class SystemConfigurationViewSet(viewsets.ModelViewSet):
    queryset = SystemConfiguration.objects.all()
    serializer_class = SystemConfigurationSerializer
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["category"]

    def perform_create(self, serializer):
        obj = serializer.save(updated_by=self.request.user)
        log_audit_event(
            self.request,
            action="SYSTEM_CONFIG_CREATED",
            resource_type="SystemConfiguration",
            resource_id=obj.key,
        )

    def perform_update(self, serializer):
        obj = serializer.save(updated_by=self.request.user)
        log_audit_event(
            self.request,
            action="SYSTEM_CONFIG_UPDATED",
            resource_type="SystemConfiguration",
            resource_id=obj.key,
        )
