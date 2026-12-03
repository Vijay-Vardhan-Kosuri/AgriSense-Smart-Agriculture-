"""
Core relational models for RBAC, Users, Notifications, Advisories,
Support Tickets, Audit Logs, and System Configuration.
"""

from __future__ import annotations

import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class RoleCode(models.TextChoices):
    SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
    PLATFORM_ADMIN = "PLATFORM_ADMIN", "Platform Admin"
    ML_DATA_ADMIN = "ML_DATA_ADMIN", "ML & Data Science Admin"
    AGRONOMIST = "AGRONOMIST", "Agricultural Expert / Agronomist"
    FIELD_OFFICER = "FIELD_OFFICER", "Field Officer"
    MARKET_ANALYST = "MARKET_ANALYST", "Market Analyst"
    FARMER = "FARMER", "Farmer"


class Role(models.Model):
    code = models.CharField(max_length=32, choices=RoleCode.choices, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    hierarchy_level = models.PositiveSmallIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["hierarchy_level", "code"]

    def __str__(self) -> str:
        return f"{self.code} ({self.name})"


class Permission(models.Model):
    code = models.CharField(max_length=64, unique=True, db_index=True)
    module = models.CharField(max_length=48, db_index=True)
    description = models.CharField(max_length=255)

    class Meta:
        ordering = ["module", "code"]

    def __str__(self) -> str:
        return self.code


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="permission_roles")
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("role", "permission")

    def __str__(self) -> str:
        return f"{self.role.code} -> {self.permission.code}"


class UserManager(BaseUserManager):
    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_verified", True)
        extra_fields.setdefault("email_verified", True)
        user = self.create_user(email, password, **extra_fields)
        role, _ = Role.objects.get_or_create(
            code=RoleCode.SUPER_ADMIN,
            defaults={"name": "Super Admin", "hierarchy_level": 1},
        )
        UserRole.objects.get_or_create(user=user, role=role)
        return user


class User(AbstractBaseUser, PermissionsMixin):
    LANGUAGE_CHOICES = [("en", "English"), ("te", "Telugu")]

    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    mobile_number = models.CharField(max_length=20, blank=True)
    preferred_language = models.CharField(max_length=8, choices=LANGUAGE_CHOICES, default="en")
    state = models.CharField(max_length=80, blank=True)
    district = models.CharField(max_length=80, blank=True)

    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)

    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"

    def get_role_codes(self) -> list[str]:
        return list(self.user_roles.select_related("role").values_list("role__code", flat=True))

    @property
    def primary_role(self) -> str:
        roles = list(
            self.user_roles.select_related("role")
            .order_by("role__hierarchy_level")
            .values_list("role__code", flat=True)
        )
        return roles[0] if roles else RoleCode.FARMER

    def has_role(self, *role_codes: str) -> bool:
        user_roles = set(self.get_role_codes())
        return bool(user_roles.intersection(set(role_codes)))

    def has_perm_code(self, perm_code: str) -> bool:
        if self.has_role(RoleCode.SUPER_ADMIN):
            return True
        return RolePermission.objects.filter(
            role__user_roles__user=self, permission__code=perm_code
        ).exists()


class UserRole(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_roles")
    assigned_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_roles"
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "role")

    def __str__(self) -> str:
        return f"{self.user.email} -> {self.role.code}"


class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self) -> bool:
        return (not self.used) and timezone.now() < self.expires_at


class Notification(models.Model):
    CATEGORY_CHOICES = [
        ("WEATHER_ALERT", "Weather Alert"),
        ("RAINFALL_WARNING", "Rainfall Warning"),
        ("IRRIGATION_REMINDER", "Irrigation Reminder"),
        ("DISEASE_UPDATE", "Disease Detection Update"),
        ("MARKET_MOVEMENT", "Market Price Movement"),
        ("ACCOUNT_VERIFICATION", "Account & Farm Verification"),
        ("ANNOUNCEMENT", "Platform Announcement"),
    ]
    SEVERITY_CHOICES = [("INFO", "Info"), ("WARNING", "Warning"), ("CRITICAL", "Critical")]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=180)
    message = models.TextField()
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="ANNOUNCEMENT")
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default="INFO")
    is_read = models.BooleanField(default=False, db_index=True)
    link = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read"])]


class Advisory(models.Model):
    CATEGORY_CHOICES = [
        ("CROP_GUIDANCE", "Crop Guidance"),
        ("PEST_DISEASE", "Pest & Disease Advisory"),
        ("IRRIGATION", "Water & Irrigation"),
        ("SOIL_HEALTH", "Soil Health Management"),
        ("ANNOUNCEMENT", "Platform Announcement"),
        ("CALENDAR", "Seasonal Crop Calendar"),
    ]
    author = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="advisories")
    title = models.CharField(max_length=200)
    title_te = models.CharField(max_length=240, blank=True)
    summary = models.CharField(max_length=400)
    content = models.TextField()
    content_te = models.TextField(blank=True)
    crop_name = models.CharField(max_length=80, blank=True, db_index=True)
    state = models.CharField(max_length=80, blank=True)
    season = models.CharField(max_length=24, blank=True)
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="CROP_GUIDANCE")
    is_announcement = models.BooleanField(default=False, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class SupportTicket(models.Model):
    STATUS_CHOICES = [("OPEN", "Open"), ("IN_PROGRESS", "In Progress"), ("RESOLVED", "Resolved"), ("CLOSED", "Closed")]
    PRIORITY_CHOICES = [("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High")]

    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="support_tickets")
    assigned_to = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_tickets"
    )
    subject = models.CharField(max_length=180)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="OPEN")
    priority = models.CharField(max_length=16, choices=PRIORITY_CHOICES, default="MEDIUM")
    resolution_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class AuditLog(models.Model):
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs")
    actor_email = models.CharField(max_length=160, blank=True)
    actor_role = models.CharField(max_length=40, blank=True)
    action = models.CharField(max_length=80, db_index=True)
    resource_type = models.CharField(max_length=80, db_index=True)
    resource_id = models.CharField(max_length=80, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    status = models.CharField(max_length=20, default="SUCCESS")
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class SystemConfiguration(models.Model):
    CATEGORY_CHOICES = [
        ("WEATHER_API", "Weather Integration"),
        ("MARKET_API", "Market Data Integration"),
        ("SECURITY", "Security & Auth"),
        ("NOTIFICATIONS", "Email & SMS Gateway"),
        ("GENERAL", "Platform Operations"),
    ]
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField(blank=True)
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="GENERAL")
    is_sensitive = models.BooleanField(default=False)
    description = models.CharField(max_length=255, blank=True)
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "key"]
