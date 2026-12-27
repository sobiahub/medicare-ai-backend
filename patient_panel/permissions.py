from rest_framework.permissions import BasePermission

class IsPatientUser(BasePermission):
    message = "Only authenticated patient accounts can access this endpoint."
    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(user and getattr(user, "is_authenticated", False)
                    and user.get("role") == "patient" and user.get("is_active", True))
