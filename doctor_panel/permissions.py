from rest_framework.permissions import BasePermission


class IsDoctorUser(BasePermission):
    message = "Doctor access is required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(
            user
            and getattr(user, "is_authenticated", False)
            and user.get("role") == "doctor"
            and user.get("is_active", True)
        )
