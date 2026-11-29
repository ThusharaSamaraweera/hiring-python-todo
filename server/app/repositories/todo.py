from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.schemas.todo import TodoCreate


class TodoRepository:
    """Persist TODO entities without owning transaction boundaries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, data: TodoCreate) -> Todo:
        """Create and flush one TODO entity."""
        todo = Todo(title=data.title, description=data.description)
        self.session.add(todo)
        self.session.flush()
        self.session.refresh(todo)
        return todo
