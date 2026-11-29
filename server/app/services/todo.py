from uuid import UUID

import structlog
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.types import TodoSort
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

    def update_todo(
        self,
        todo_id: UUID,
        *,
        title: str | None = None,
        description: str | None = None,
        description_provided: bool = False,
    ) -> Todo:
        """Update one TODO and commit the transaction."""
        logger.info(
            "Updating TODO in TODO service",
            todo_id=str(todo_id),
        )
        try:
            todo = self.repository.get_by_id(todo_id)
            if todo is None:
                raise NotFoundError("TODO not found")
            updated_todo = self.repository.update(
                todo,
                title=title,
                description=description,
                description_provided=description_provided,
            )
            self.session.commit()
            logger.info("TODO updated successfully", todo_id=str(updated_todo.id))
            return updated_todo
        except Exception:
            self.session.rollback()
            raise

    def toggle_todo(self, todo_id: UUID) -> Todo:
        """Atomically toggle one TODO's completion status and commit it."""
        logger.info(
            "Toggling TODO completion in TODO service",
            todo_id=str(todo_id),
        )
        try:
            todo = self.repository.toggle_todo(todo_id)
            if todo is None:
                raise NotFoundError("TODO not found")
            self.session.commit()
            logger.info(
                "TODO completion toggled successfully",
                todo_id=str(todo.id),
            )
            return todo
        except Exception:
            self.session.rollback()
            raise

    def delete_todo(self, todo_id: UUID) -> None:
        """Delete one TODO and commit the transaction."""
        logger.info(
            "Deleting TODO in TODO service",
            todo_id=str(todo_id),
        )
        try:
            deleted = self.repository.delete_todo(todo_id)
            if not deleted:
                raise NotFoundError("TODO not found")
            self.session.commit()
            logger.info("TODO deleted successfully", todo_id=str(todo_id))
        except Exception:
            self.session.rollback()
            raise

    def list_todos(
        self,
        done: bool | None = None,
        page: int = 1,
        limit: int = 10,
        sort: TodoSort = "newest",
        search: str | None = None,
    ) -> tuple[list[Todo], int]:
        """Return one TODO page and its filtered total."""
        logger.info(
            "Listing TODOs in TODO service",
            done=done,
            page=page,
            limit=limit,
            sort=sort,
            has_search=search is not None,
        )
        return self.repository.list_todos(
            done=done,
            page=page,
            limit=limit,
            sort=sort,
            search=search,
        )
