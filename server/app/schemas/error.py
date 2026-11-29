from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ApiResponse[T](BaseModel):
    """Typed successful API response envelope."""

    model_config = ConfigDict(populate_by_name=True)

    status: Literal["success"] = "success"
    status_code: int = Field(alias="statusCode")
    data: T
