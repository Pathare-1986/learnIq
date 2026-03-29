class AppException(Exception):
    def __init__(self, status_code: int, error: str, message: str) -> None:
        self.status_code = status_code
        self.error = error
        self.message = message
        super().__init__(message)


class DuplicateEmailException(AppException):
    def __init__(self) -> None:
        super().__init__(status_code=409, error="duplicate_email", message="Email is already registered")


class InvalidCredentialsException(AppException):
    def __init__(self) -> None:
        super().__init__(status_code=401, error="invalid_credentials", message="Invalid email or password")


class PasswordValidationException(AppException):
    def __init__(self, message: str) -> None:
        super().__init__(status_code=422, error="weak_password", message=message)


class MissingTokenException(AppException):
    def __init__(self) -> None:
        super().__init__(status_code=401, error="missing_token", message="Missing authentication token")


class InvalidTokenException(AppException):
    def __init__(self) -> None:
        super().__init__(status_code=401, error="invalid_token", message="Invalid authentication token")


class ExpiredTokenException(AppException):
    def __init__(self) -> None:
        super().__init__(status_code=401, error="expired_token", message="Authentication token has expired")
