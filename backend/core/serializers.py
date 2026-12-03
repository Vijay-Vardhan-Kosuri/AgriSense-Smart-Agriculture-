"""Serializers for Core RBAC, Users, Advisories, Notifications, Support, Audit, Config."""

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from core.models import (
    Advisory,
    AuditLog,
    Notification,
    Permission,
    Role,
    RoleCode,
    RolePermission,
    SupportTicket,
    SystemConfiguration,
    User,
    UserRole,
)


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "module", "description"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id", "code", "name", "description", "hierarchy_level", "permissions"]

    def get_permissions(self, obj):
        return list(
            obj.role_permissions.select_related("permission").values_list("permission__code", flat=True)
        )


class UserSummarySerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    primary_role = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "mobile_number",
            "preferred_language",
            "state",
            "district",
            "is_active",
            "is_verified",
            "email_verified",
            "roles",
            "primary_role",
            "created_at",
            "last_login",
        ]
        read_only_fields = ["id", "created_at", "last_login"]

    def get_roles(self, obj):
        return obj.get_role_codes()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    mobile_number = serializers.CharField(max_length=20, required=False, allow_blank=True)
    preferred_language = serializers.ChoiceField(choices=["en", "te"], default="en")
    state = serializers.CharField(max_length=80, required=False, allow_blank=True)
    district = serializers.CharField(max_length=80, required=False, allow_blank=True)
    mandal = serializers.CharField(max_length=80, required=False, allow_blank=True)
    village = serializers.CharField(max_length=80, required=False, allow_blank=True)

    def validate_email(self, value):
        email = value.lower().strip()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_password(self, value):
        validate_password(value)
        return value


class AdminCreateUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    mobile_number = serializers.CharField(max_length=20, required=False, allow_blank=True)
    preferred_language = serializers.ChoiceField(choices=["en", "te"], default="en")
    state = serializers.CharField(max_length=80, required=False, allow_blank=True)
    district = serializers.CharField(max_length=80, required=False, allow_blank=True)
    role_code = serializers.ChoiceField(choices=RoleCode.choices)
    is_verified = serializers.BooleanField(default=True)

    def validate_email(self, value):
        email = value.lower().strip()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_password(self, value):
        validate_password(value)
        return value


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["full_name", "mobile_number", "preferred_language", "state", "district"]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "category", "severity", "is_read", "link", "created_at"]
        read_only_fields = ["id", "created_at"]


class AdvisorySerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True, default="AgriSense Expert")

    class Meta:
        model = Advisory
        fields = [
            "id",
            "author",
            "author_name",
            "title",
            "title_te",
            "summary",
            "content",
            "content_te",
            "crop_name",
            "state",
            "season",
            "category",
            "is_announcement",
            "is_published",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "author", "created_at", "updated_at"]


class SupportTicketSerializer(serializers.ModelSerializer):
    created_by_email = serializers.CharField(source="created_by.email", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "created_by",
            "created_by_email",
            "created_by_name",
            "assigned_to",
            "subject",
            "description",
            "status",
            "priority",
            "resolution_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_role",
            "action",
            "resource_type",
            "resource_id",
            "ip_address",
            "status",
            "details",
            "created_at",
        ]


class SystemConfigurationSerializer(serializers.ModelSerializer):
    value_display = serializers.SerializerMethodField()

    class Meta:
        model = SystemConfiguration
        fields = [
            "id",
            "key",
            "value",
            "value_display",
            "category",
            "is_sensitive",
            "description",
            "updated_at",
        ]
        extra_kwargs = {"value": {"write_only": True}}

    def get_value_display(self, obj):
        if obj.is_sensitive and obj.value:
            return "••••••••" + obj.value[-4:] if len(obj.value) > 4 else "••••"
        return obj.value
