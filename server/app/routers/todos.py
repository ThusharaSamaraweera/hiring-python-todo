from typing import Annotated
from uuid import UUID

import structlog
from fastapi import APIRouter, Query, status

from app.dependencies import TodoServiceDependency
from app.schemas.error import ApiResponse, ErrorResponse
from app.schemas.pagination import PaginationMetadata
from app.schemas.todo import TodoCreate, TodoListQuery, TodoListResponse, TodoResponse

router = APIRouter(prefix="/api/todos", tags=["todos"])
logger = structlog.get_logger(__name__)


@router.post(
    "",
    response_model=ApiResponse[TodoResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def create_todo(
    data: TodoCreate,
    service: TodoServiceDependency,
) -> ApiResponse[TodoResponse]:
    """Create a TODO item."""
    logger.info("Creating TODO in TODO router")
    todo = service.create_todo(data)
    return ApiResponse(
        statusCode=status.HTTP_201_CREATED,
        data=TodoResponse.model_validate(todo),
    )


@router.get(
    "",
    response_model=ApiResponse[TodoListResponse],
    status_code=status.HTTP_200_OK,
    responses={
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def list_todos(
    query: Annotated[TodoListQuery, Query()],
    service: TodoServiceDependency,
) -> ApiResponse[TodoListResponse]:
    """List TODO items with filtering, pagination, and sorting."""
    logger.info(
        "Listing TODOs in TODO router",
        done=query.done,
        page=query.page,
        limit=query.limit,
        sort=query.sort,
        has_search=query.search is not None,
    )
    todos, total_items = service.list_todos(
        done=query.done,
        page=query.page,
        limit=query.limit,
        sort=query.sort,
        search=query.search,
    )
    total_pages = (total_items + query.limit - 1) // query.limit
    return ApiResponse(
        statusCode=status.HTTP_200_OK,
        data=TodoListResponse(
            items=[TodoResponse.model_validate(todo) for todo in todos],
            pagination=PaginationMetadata(
                page=query.page,
                limit=query.limit,
                totalItems=total_items,
                totalPages=total_pages,
            ),
        ),
    )


@router.get(
    "/{todo_id}",
    response_model=ApiResponse[TodoResponse],
    status_code=status.HTTP_200_OK,
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def get_todo_by_id(
    todo_id: UUID,
    service: TodoServiceDependency,
) -> ApiResponse[TodoResponse]:
    """Retrieve one TODO item by UUID."""
    logger.info(
        "Getting TODO by ID in TODO router",
        todo_id=str(todo_id),
    )
    todo = service.get_todo_by_id(todo_id)
    return ApiResponse(
        statusCode=status.HTTP_200_OK,
        data=TodoResponse.model_validate(todo),
    )
