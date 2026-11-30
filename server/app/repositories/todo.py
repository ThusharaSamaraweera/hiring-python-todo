from datetime import UTC, datetime
from uuid import UUID

import structlog
from sqlalchemy import ColumnElement, delete, func, not_, or_, select, update
from sqlalchemy.orm import Session

from app.core.types import TodoSort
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

    def update(
        self,
        todo: Todo,
        *,
        title: str | None = None,
        description: str | None = None,
        description_provided: bool = False,
    ) -> Todo:
        """Update supplied TODO fields without committing the transaction."""
        logger.info(
            "Updating TODO in TODO repository",
            todo_id=str(todo.id),
        )
        if title is not None:
            todo.title = title
        if description_provided:
            todo.description = description
        todo.updated_at = datetime.now(UTC)
        self.session.flush()
        self.session.refresh(todo)
        return todo

    def toggle_todo(self, todo_id: UUID) -> Todo | None:
        """Atomically toggle completion and return the updated TODO."""
        logger.info(
            "Toggling TODO completion in TODO repository",
            todo_id=str(todo_id),
        )
        statement = (
            update(Todo)
            .where(Todo.id == todo_id)
            .values(
                done=not_(Todo.done),
                updated_at=datetime.now(UTC),
            )
            .returning(Todo)
        )
        return self.session.execute(statement).scalar_one_or_none()

    def delete_todo(self, todo_id: UUID) -> bool:
        """Delete one TODO without committing the transaction."""
        logger.info(
            "Deleting TODO in TODO repository",
            todo_id=str(todo_id),
        )
        statement = delete(Todo).where(Todo.id == todo_id).returning(Todo.id)
        deleted_id = self.session.execute(statement).scalar_one_or_none()
        return deleted_id is not None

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
            "Listing TODOs in TODO repository",
            done=done,
            page=page,
            limit=limit,
            sort=sort,
            has_search=search is not None,
        )
        filters: list[ColumnElement[bool]] = []
        if done is not None:
            filters.append(Todo.done == done)
        if search is not None:
            filters.append(
                or_(
                    Todo.title.icontains(search, autoescape=True),
                    Todo.description.icontains(search, autoescape=True),
                ),
            )

        count_statement = select(func.count()).select_from(Todo).where(*filters)
        total_items = self.session.execute(count_statement).scalar_one()

        ordering = {
            "newest": Todo.created_at.desc(),
            "oldest": Todo.created_at.asc(),
            "recentlyModified": Todo.updated_at.desc(),
        }[sort]
        offset = (page - 1) * limit
        statement = select(Todo).where(*filters).order_by(ordering).offset(offset).limit(limit)
        items = list(self.session.scalars(statement).all())
        return items, total_items
