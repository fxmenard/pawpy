"""Exceptions raised by pypaw."""

from typing import Optional


class PAWException(Exception):
    """Base class for every pypaw error."""


class PAWAuthenticationException(PAWException):
    """Authentication failed or the token could not be obtained / refreshed."""


class PAWRestException(PAWException):
    """The PAW server answered with an HTTP error status."""

    def __init__(self, message: str, status_code: int, reason: str = "", url: str = "", headers=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.reason = reason
        self.url = url
        self.headers = dict(headers or {})

    def __str__(self) -> str:
        return f"{self.status_code} {self.reason} for {self.url}: {self.message}"


class PAWVersionException(PAWException):
    """The feature needs a newer PAW release than the one connected to."""

    def __init__(self, feature: str, required: str, actual: Optional[str] = None):
        msg = f"'{feature}' requires Planning Analytics Workspace {required} or later"
        if actual:
            msg += f" (connected to {actual})"
        super().__init__(msg)
