from collections.abc import Sequence
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from app.core.exceptions import ApplicationError
from app.schemas.error import ErrorResponse, ValidationFieldError


def _format_field_location(location: Sequence[Any]) -> str:
    """Convert validation locations into safe client-facing field paths."""
    parts = [str(part) for part in location if part != "body"]
    return ".".join(parts) or "body"


def _error_content(
    *,
    status_code: int,
    message: str,
    error_code: str,
    is_custom_error: bool = False,
    errors: list[ValidationFieldError] | None = None,
) -> dict[str, Any]:
    """Serialize an error envelope using its public camelCase aliases."""
    return ErrorResponse(
        statusCode=status_code,
        message=message,
        errorCode=error_code,
        isCustomError=is_custom_error,
        errors=errors,
    ).model_dump(by_alias=True, exclude_none=True)


async def application_exception_handler(_: Request, exception: Exception) -> JSONResponse:
    """Serialize an intentional application error."""
    application_error = cast(ApplicationError, exception)
    return JSONResponse(
        status_code=application_error.status_code,
        content=_error_content(
            status_code=application_error.status_code,
            message=application_error.message,
            error_code=application_error.error_code,
            is_custom_error=application_error.is_custom_error,
        ),
    )


async def request_validation_exception_handler(
    _: Request,
    exception: Exception,
) -> JSONResponse:
    """Return safe field-level details for malformed requests."""
    validation_exception = cast(RequestValidationError, exception)
    errors = []
    for error in validation_exception.errors():
        message = (
            "Malformed JSON request."
            if error.get("type") == "json_invalid"
            else str(error.get("msg", "Request validation failed"))
        )
        errors.append(
            ValidationFieldError(
                field=_format_field_location(error.get("loc", ())),
                message=message,
            )
        )
    return JSONResponse(
        status_code=422,
        content=_error_content(
            status_code=422,
            message="Request validation failed",
            error_code="422",
            errors=errors,
        ),
    )


async def http_exception_handler(
    _: Request,
    exception: Exception,
) -> Response:
    """Return a consistent response while preserving status and headers."""
    http_exception = cast(StarletteHTTPException, exception)
    if http_exception.status_code == 204:
        return Response(status_code=204, headers=http_exception.headers)

    message = http_exception.detail if isinstance(http_exception.detail, str) else "Request failed"
    return JSONResponse(
        status_code=http_exception.status_code,
        content=_error_content(
            status_code=http_exception.status_code,
            message=message,
            error_code=str(http_exception.status_code),
        ),
        headers=http_exception.headers,
    )


async def unexpected_exception_handler(_: Request, __: Exception) -> JSONResponse:
    """Return a safe response for unexpected application failures."""
    return JSONResponse(
        status_code=500,
        content=_error_content(
            status_code=500,
            message="Internal server error",
            error_code="500",
        ),
    )


def register_exception_handlers(application: FastAPI) -> None:
    """Register centralized application exception handlers."""
    application.add_exception_handler(ApplicationError, application_exception_handler)
    application.add_exception_handler(
        RequestValidationError,
        request_validation_exception_handler,
    )
    application.add_exception_handler(StarletteHTTPException, http_exception_handler)
    application.add_exception_handler(Exception, unexpected_exception_handler)
