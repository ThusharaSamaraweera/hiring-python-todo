from uuid import UUID

import structlog
from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.schemas.todo import TodoCreate

logger = structlog.get_logger(__name__)


class TodoRepository:
    """Persist TODO entities without owning transaction boundaries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, data: TodoCreate) -> Todo:
        """Create and flush one TODO entity."""
        logger.info("Creating TODO in TODO repository")
        todo = Todo(title=data.title, description=data.description)
        self.session.add(todo)
        self.session.flush()
        self.session.refresh(todo)
        return todo

    def get_by_id(self, todo_id: UUID) -> Todo | None:
        """Return one TODO by primary key without changing the transaction."""
        logger.info(
            "Getting TODO by ID in TODO repository",
            todo_id=str(todo_id),
        )
        return self.session.get(Todo, todo_id)
