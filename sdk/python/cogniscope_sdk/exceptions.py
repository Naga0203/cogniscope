class CogniscopeSDKError(Exception):
    """Base SDK error."""


class CogniscopeAPIError(CogniscopeSDKError):
    """Raised when Cogniscope API returns an error."""