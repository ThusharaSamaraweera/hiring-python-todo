class ApplicationError(Exception):
    """Base class for safe, client-facing application errors."""

    def __init__(
        self,
        message: str,
        status_code: int,
        error_code: str | None = None,
        is_custom_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code if error_code is not None else str(status_code)
        self.is_custom_error = is_custom_error


class NotFoundError(ApplicationError):
    """Reusable application error for missing resources."""

    def __init__(
        self,
        message: str = "Resource not found",
        error_code: str | None = None,
        is_custom_error: bool = False,
    ) -> None:
        super().__init__(
            message=message,
            status_code=404,
            error_code=error_code,
            is_custom_error=is_custom_error,
        )
