import structlog
from fastapi import APIRouter, status

from app.dependencies import TodoServiceDependency
from app.schemas.error import ApiResponse, ErrorResponse
from app.schemas.todo import TodoCreate, TodoResponse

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
