from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from core.views import (
    AdvisoryViewSet,
    AuditLogViewSet,
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MeView,
    NotificationViewSet,
    PermissionViewSet,
    RegisterView,
    ResetPasswordView,
    RoleViewSet,
    SupportTicketViewSet,
    SystemConfigurationViewSet,
    UserManagementViewSet,
)

router = DefaultRouter()
router.register("users", UserManagementViewSet, basename="users")
router.register("roles", RoleViewSet, basename="roles")
router.register("permissions", PermissionViewSet, basename="permissions")
router.register("notifications", NotificationViewSet, basename="notifications")
router.register("advisories", AdvisoryViewSet, basename="advisories")
router.register("support-tickets", SupportTicketViewSet, basename="support-tickets")
router.register("audit-logs", AuditLogViewSet, basename="audit-logs")
router.register("system-config", SystemConfigurationViewSet, basename="system-config")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("auth/forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("auth/reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("", include(router.urls)),
]
