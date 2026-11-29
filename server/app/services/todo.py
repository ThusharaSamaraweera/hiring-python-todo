from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.repositories.todo import TodoRepository
from app.schemas.todo import TodoCreate


class TodoService:
    """Coordinate TODO creation and its transaction boundary."""

    def __init__(self, repository: TodoRepository, session: Session) -> None:
        self.repository = repository
        self.session = session

    def create_todo(self, data: TodoCreate) -> Todo:
        """Create and commit one TODO, rolling back failed operations."""
        try:
            todo = self.repository.create(data)
            self.session.commit()
            return todo
        except Exception:
            self.session.rollback()
            raise
