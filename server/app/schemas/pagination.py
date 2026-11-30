from pydantic import BaseModel, ConfigDict, Field


class PaginationMetadata(BaseModel):
    """Pagination details for a TODO collection response."""

    model_config = ConfigDict(populate_by_name=True)

    page: int
    limit: int
    total_items: int = Field(alias="totalItems")
    total_pages: int = Field(alias="totalPages")
