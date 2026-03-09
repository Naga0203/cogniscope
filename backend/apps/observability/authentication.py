import hashlib

from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import IngestAPIKey


class APIKeyAuthentication(BaseAuthentication):
    """Authenticates SDK ingestion requests with `X-API-Key` or Bearer token."""

    def authenticate(self, request):
        raw_key = request.headers.get("X-API-Key", "")

        if not raw_key:
            auth = get_authorization_header(request).split()
            if len(auth) == 2 and auth[0].lower() == b"bearer":
                raw_key = auth[1].decode("utf-8")

        if not raw_key:
            return None

        key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        api_key = (
            IngestAPIKey.objects.select_related("project")
            .filter(
                key_hash=key_hash,
                is_active=True,
                project__is_active=True,
            )
            .first()
        )

        if api_key is None:
            raise AuthenticationFailed("Invalid API key.")

        api_key.last_used_at = timezone.now()
        api_key.save(update_fields=["last_used_at"])

        return (AnonymousUser(), api_key)