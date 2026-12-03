"""
Centralized Role-Based Access Control (RBAC) & Data Ownership Permissions.
Never relies on frontend route protection; enforces least privilege on every API endpoint.
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS

from core.models import RoleCode


class HasAnyRole(BasePermission):
    """View-level role guard: set `allowed_roles = (...)` on the view."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        roles = getattr(view, "allowed_roles", self.allowed_roles)
        if not roles:
            return True
        if user.has_role(RoleCode.SUPER_ADMIN):
            return True
        return user.has_role(*roles)


def require_roles(*role_codes: str):
    """Factory creating a DRF Permission class restricted to given RoleCode values (+ SUPER_ADMIN)."""

    class _RolePermission(BasePermission):
        def has_permission(self, request, view) -> bool:
            user = request.user
            if not user or not user.is_authenticated or not user.is_active:
                return False
            if user.has_role(RoleCode.SUPER_ADMIN):
                return True
            return user.has_role(*role_codes)

    _RolePermission.__name__ = f"RequireRoles_{'_'.join(role_codes)}"
    return _RolePermission


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.has_role(RoleCode.SUPER_ADMIN)
        )


class IsFarmerOwnerOrAuthorizedStaff(BasePermission):
    """
    Object-level isolation:
    - SUPER_ADMIN & PLATFORM_ADMIN & AGRONOMIST (read/review): authorized as appropriate
    - FIELD_OFFICER: ONLY farmers/farms assigned to them via FarmAssignment
    - FARMER: ONLY their own private records
    """

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.has_role(RoleCode.SUPER_ADMIN):
            return True

        # Resolve owner user from object
        owner_user = None
        farm_obj = None
        if hasattr(obj, "user") and getattr(obj, "user", None) is not None:
            owner_user = obj.user
        elif hasattr(obj, "farmer") and getattr(obj, "farmer", None) is not None:
            owner_user = obj.farmer.user
            if hasattr(obj, "area_ha"):
                farm_obj = obj
        elif hasattr(obj, "farm") and getattr(obj, "farm", None) is not None:
            farm_obj = obj.farm
            owner_user = obj.farm.farmer.user

        if user.has_role(RoleCode.FARMER):
            return owner_user == user

        if user.has_role(RoleCode.FIELD_OFFICER):
            from agriculture.models import FarmAssignment

            if farm_obj is not None:
                return FarmAssignment.objects.filter(
                    field_officer=user, farm=farm_obj, is_active=True
                ).exists()
            if owner_user is not None:
                return FarmAssignment.objects.filter(
                    field_officer=user, farmer__user=owner_user, is_active=True
                ).exists()
            return False

        if user.has_role(RoleCode.AGRONOMIST) and request.method in SAFE_METHODS:
            return True

        if user.has_role(RoleCode.PLATFORM_ADMIN):
            return True

        return False
