from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
