class LibraryError(Exception):
    """Base class for errors shown to the user."""


class NotFound(LibraryError):
    pass


class InvalidInput(LibraryError):
    pass


class Unauthorized(LibraryError):
    """Not logged in, or wrong login (HTTP 401)."""


class Forbidden(LibraryError):
    """Logged in, but the account may not do this (HTTP 403)."""
