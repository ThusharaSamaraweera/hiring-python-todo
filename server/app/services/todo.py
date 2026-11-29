import structlog
from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.repositories.todo import TodoRepository
from app.schemas.todo import TodoCreate

logger = structlog.get_logger(__name__)


class TodoService:
    """Coordinate TODO creation and its transaction boundary."""

    def __init__(self, repository: TodoRepository, session: Session) -> None:
        self.repository = repository
        self.session = session

    def create_todo(self, data: TodoCreate) -> Todo:
        """Create and commit one TODO, rolling back failed operations."""
        logger.info("Creating TODO in TODO service")
        try:
            todo = self.repository.create(data)
            self.session.commit()
            logger.info("TODO created successfully", todo_id=str(todo.id))
            return todo
        except Exception:
            self.session.rollback()
            raise
