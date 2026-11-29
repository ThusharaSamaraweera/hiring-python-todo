from uuid import UUID

import structlog
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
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

    def get_todo_by_id(self, todo_id: UUID) -> Todo:
        """Return one TODO or raise the shared not-found application error."""
        logger.info(
            "Getting TODO by ID in TODO service",
            todo_id=str(todo_id),
        )
        todo = self.repository.get_by_id(todo_id)
        if todo is None:
            raise NotFoundError("TODO not found")
        return todo
