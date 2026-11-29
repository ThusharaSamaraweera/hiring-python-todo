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
