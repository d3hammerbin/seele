"""Core exceptions for the application."""


class BaseAppException(Exception):
    """Base exception for application-specific errors."""
    pass


class NotFoundException(BaseAppException):
    """Exception raised when a resource is not found."""
    pass


class ValidationException(BaseAppException):
    """Exception raised when validation fails."""
    pass


class AuthenticationException(BaseAppException):
    """Exception raised when authentication fails."""
    pass


class AuthorizationException(BaseAppException):
    """Exception raised when authorization fails."""
    pass


class DuplicateResourceException(BaseAppException):
    """Exception raised when trying to create a duplicate resource."""
    pass


class InvalidOperationException(BaseAppException):
    """Exception raised when an invalid operation is attempted."""
    pass