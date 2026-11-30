import os
from collections.abc import Generator
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import TestSettings


def _configure_test_environment() -> str:
    process_value = os.environ.get("TEST_DATABASE_URL")
    if process_value is not None:
        if not process_value.strip():
            raise RuntimeError("TEST_DATABASE_URL must be configured for integration tests.")
        test_database_url = process_value.strip()
    else:
        configured_url = TestSettings().test_database_url
        if configured_url is None:
            raise RuntimeError("TEST_DATABASE_URL must be configured for integration tests.")
        test_database_url = configured_url.get_secret_value().strip()
        if not test_database_url:
            raise RuntimeError("TEST_DATABASE_URL must be configured for integration tests.")

    try:
        parsed_url = urlsplit(test_database_url)
        valid_target = (
            parsed_url.scheme == "postgresql+psycopg"
            and parsed_url.hostname is not None
            and parsed_url.path.strip("/") == "todo_test"
        )
    except ValueError:
        valid_target = False
    if not valid_target:
        raise RuntimeError("TEST_DATABASE_URL must target the todo_test database.")

    development_database_url = os.environ.get("DATABASE_URL")
    if development_database_url and development_database_url == test_database_url:
        raise RuntimeError("TEST_DATABASE_URL must differ from DATABASE_URL.")

    os.environ["APP_ENV"] = "testing"
    os.environ["DATABASE_URL"] = test_database_url
    os.environ["CORS_ALLOWED_ORIGINS"] = '["http://localhost:5173"]'
    return test_database_url


TEST_DATABASE_URL = _configure_test_environment()


@pytest.fixture(scope="session")
def test_engine() -> Generator[Engine]:
    database_engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"connect_timeout": 5, "options": "-c timezone=UTC"},
        pool_pre_ping=True,
    )
    migration_config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    command.upgrade(migration_config, "head")
    yield database_engine
    database_engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Generator[Session]:
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(test_engine: Engine, db_session: Session) -> Generator[TestClient]:
    from app.db.session import get_db_session
    from app.main import compose_application, create_app

    application: FastAPI = create_app()
    application.state.database_engine = test_engine

    def override_db_session() -> Generator[Session]:
        yield db_session

    application.dependency_overrides[get_db_session] = override_db_session
    with TestClient(compose_application(application)) as test_client:
        yield test_client
    application.dependency_overrides.clear()


@pytest.fixture
def client_no_raise(test_engine: Engine, db_session: Session) -> Generator[TestClient]:
    from app.db.session import get_db_session
    from app.main import compose_application, create_app

    application: FastAPI = create_app()
    application.state.database_engine = test_engine

    def override_db_session() -> Generator[Session]:
        yield db_session

    application.dependency_overrides[get_db_session] = override_db_session
    with TestClient(
        compose_application(application),
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client
    application.dependency_overrides.clear()


@pytest.fixture
def client_http_exception(test_engine: Engine) -> Generator[TestClient]:
    from fastapi import HTTPException

    from app.dependencies import get_todo_service
    from app.main import compose_application, create_app
    from app.services.todo import TodoService

    application: FastAPI = create_app()
    application.state.database_engine = test_engine

    def raise_http_exception() -> TodoService:
        raise HTTPException(
            status_code=418,
            detail={"internal": "sensitive detail"},
            headers={"X-Test-Header": "preserved"},
        )

    application.dependency_overrides[get_todo_service] = raise_http_exception
    with TestClient(compose_application(application)) as test_client:
        yield test_client
    application.dependency_overrides.clear()
