from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.types import TodoSort
from app.schemas.pagination import PaginationMetadata


class TodoCreate(BaseModel):
    """Validated input for creating a TODO."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        """Trim title whitespace before presence and length validation."""
        return value.strip() if isinstance(value, str) else value


class TodoResponse(BaseModel):
    """Serialized TODO response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    done: bool
    created_at: datetime
    updated_at: datetime


class TodoUpdate(BaseModel):
    """Validated input for partially updating a TODO."""

    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        """Reject null or blank supplied titles after trimming whitespace."""
        if value is None:
            raise ValueError("Title must not be null")
        value = value.strip()
        if not value:
            raise ValueError("Title must not be empty")
        return value

    @model_validator(mode="after")
    def validate_update(self) -> Self:
        """Require at least one editable field in the request body."""
        if not self.model_fields_set.intersection({"title", "description"}):
            raise ValueError("At least one field must be provided")
        return self


class TodoListQuery(BaseModel):
    """Validated query parameters for listing TODOs."""

    done: bool | None = None
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=10, ge=1, le=100)
    sort: TodoSort = "newest"
    search: str | None = Field(
        default=None,
        description="Case-insensitive substring search across title and description.",
    )

    @field_validator("search")
    @classmethod
    def normalize_search(cls, value: str | None) -> str | None:
        """Trim search text and treat empty values as no filter."""
        if value is None:
            return None
        return value.strip() or None


class TodoListResponse(BaseModel):
    """Serialized paginated TODO collection response."""

    items: list[TodoResponse]
    pagination: PaginationMetadata
