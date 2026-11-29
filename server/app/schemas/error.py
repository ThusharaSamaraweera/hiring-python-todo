from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ValidationFieldError(BaseModel):
    """One request validation failure associated with an input field."""

    field: str
    message: str


class ApiResponse[T](BaseModel):
    """Typed successful API response envelope."""

    model_config = ConfigDict(populate_by_name=True)

    status: Literal["success"] = "success"
    status_code: int = Field(alias="statusCode")
    data: T
    message: str | None = None


class ErrorResponse(BaseModel):
    """Standard API error response envelope."""

    model_config = ConfigDict(populate_by_name=True)

    status: Literal["error"] = "error"
    status_code: int = Field(alias="statusCode")
    message: str
    error_code: str = Field(alias="errorCode")
    is_custom_error: bool = Field(default=False, alias="isCustomError")
    errors: list[ValidationFieldError] | None = None
