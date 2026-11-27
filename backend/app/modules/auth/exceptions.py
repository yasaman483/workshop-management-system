class AuthError(Exception):
    """The root cause of all errors in the user accounts module."""


class PhoneAlreadyExistsError(AuthError):
    def __init__(self, message: str = "Phone number is already registered"):
        super().__init__(message)


class InvalidCredentialsError(AuthError):
    def __init__(self, message: str = "Invalid phone number or password"):
        super().__init__(message)


class AccountDisabledError(AuthError):
    def __init__(self, message: str = "Account is disabled"):
        super().__init__(message)


class AccountLockedError(AuthError):
    def __init__(self, message: str = "Too many failed attempts, try again later"):
        super().__init__(message)


class InvalidRefreshTokenError(AuthError):
    def __init__(self, message: str = "Invalid refresh token"):
        super().__init__(message)


class RefreshTokenReuseError(InvalidRefreshTokenError):
    def __init__(self, message: str = "Refresh token was already used"):
        super().__init__(message)