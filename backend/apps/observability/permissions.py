from rest_framework.permissions import BasePermission

from .models import IngestAPIKey


class HasValidAPIKey(BasePermission):
    """Allows access only to requests authenticated by an active ingest key."""

    def has_permission(self, request, view):
        return isinstance(getattr(request, "auth", None), IngestAPIKey)