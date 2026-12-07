from rest_framework import permissions


class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)


class IsOwnerOrStaffOrReadOnly(permissions.BasePermission):
    """Allow reads to everyone and writes only to the creator or staff."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.user and request.user.is_staff:
            return True
        owner_id = getattr(obj, "creator_id", None)
        if owner_id is None:
            owner_id = getattr(obj, "user_id", None)
        return owner_id == getattr(request.user, "id", None)


class IsAuthorOrStaffOrReadOnly(permissions.BasePermission):
    """Allow reads to everyone and writes only to the comment author or staff."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.user and request.user.is_staff:
            return True
        return getattr(obj, "author_id", None) == getattr(request.user, "id", None)


# Backwards-compatible alias for code that imported the previous name.
IsOwnerOrAdminOrReadOnly = IsOwnerOrStaffOrReadOnly
