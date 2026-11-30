from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.repositories.todo import TodoRepository
from app.services.todo import TodoService

DbSession = Annotated[Session, Depends(get_db_session)]


def get_todo_repository(session: DbSession) -> TodoRepository:
    """Provide a TODO repository using the request-scoped session."""
    return TodoRepository(session)


def get_todo_service(
    session: DbSession,
    repository: Annotated[TodoRepository, Depends(get_todo_repository)],
) -> TodoService:
    """Provide a TODO service sharing the request-scoped session."""
    return TodoService(repository, session)


TodoServiceDependency = Annotated[TodoService, Depends(get_todo_service)]
