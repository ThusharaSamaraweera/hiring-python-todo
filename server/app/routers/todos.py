from fastapi import APIRouter, status

from app.dependencies import TodoServiceDependency
from app.schemas.error import ApiResponse
from app.schemas.todo import TodoCreate, TodoResponse

router = APIRouter(prefix="/api/todos", tags=["todos"])


@router.post(
    "",
    response_model=ApiResponse[TodoResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_todo(
    data: TodoCreate,
    service: TodoServiceDependency,
) -> ApiResponse[TodoResponse]:
    """Create a TODO item."""
    todo = service.create_todo(data)
    return ApiResponse(
        statusCode=status.HTTP_201_CREATED,
        data=TodoResponse.model_validate(todo),
    )
