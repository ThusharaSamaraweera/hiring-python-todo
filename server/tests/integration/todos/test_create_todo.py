from datetime import datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.repositories.todo import TodoRepository
from app.schemas.todo import TodoCreate


def test_create_todo_returns_and_persists_todo(
    client: TestClient,
    db_session: Session,
    test_engine: Engine,
) -> None:
    response = client.post(
        "/api/todos",
        json={"title": "  Finish assessment  ", "description": "Review the API"},
    )

    assert response.status_code == 201
    envelope = response.json()
    body = envelope["data"]
    todo_id = UUID(body["id"])
    created_at = datetime.fromisoformat(body["created_at"])
    updated_at = datetime.fromisoformat(body["updated_at"])
    persisted = db_session.scalar(select(Todo).where(Todo.id == todo_id))

    assert envelope["status"] == "success"
    assert envelope["statusCode"] == 201
    assert body["title"] == "Finish assessment"
    assert body["description"] == "Review the API"
    assert body["done"] is False
    assert created_at.utcoffset() == timedelta(0)
    assert updated_at.utcoffset() == timedelta(0)
    assert persisted is not None
    assert persisted.title == "Finish assessment"

    outside_connection = test_engine.connect()
    try:
        visible_outside_transaction = outside_connection.scalar(
            select(func.count()).select_from(Todo).where(Todo.id == todo_id),
        )
    finally:
        outside_connection.close()
    assert visible_outside_transaction == 0


def test_create_todo_without_description_returns_null_description(
    client: TestClient,
) -> None:
    response = client.post("/api/todos", json={"title": "Title only"})

    assert response.status_code == 201
    envelope = response.json()
    assert envelope["status"] == "success"
    assert envelope["statusCode"] == 201
    assert envelope["data"]["description"] is None


def test_invalid_create_request_returns_validation_error_without_persisting(
    client: TestClient,
    db_session: Session,
) -> None:
    before_count = db_session.query(Todo).count()

    response = client.post("/api/todos", json={"title": "   "})

    after_count = db_session.query(Todo).count()
    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errorCode"] == "422"
    assert body["isCustomError"] is False
    assert body["errors"][0]["field"] == "title"
    assert body["errors"][0]["message"]
    assert after_count == before_count


def test_failed_creation_rolls_back_database_changes(
    client_no_raise: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    title = "Rollback verification"
    flushed_id: dict[str, UUID] = {}

    def fail_after_flush(self: TodoRepository, data: TodoCreate) -> Todo:
        todo = Todo(title=data.title, description=data.description)
        self.session.add(todo)
        self.session.flush()
        flushed_id["value"] = todo.id
        raise RuntimeError("forced creation failure")

    monkeypatch.setattr(TodoRepository, "create", fail_after_flush)

    response = client_no_raise.post("/api/todos", json={"title": title})

    assert response.status_code == 500
    assert response.json() == {
        "status": "error",
        "statusCode": 500,
        "message": "Internal server error",
        "errorCode": "500",
        "isCustomError": False,
    }
    assert "forced creation failure" not in response.text
    assert "value" in flushed_id
    assert db_session.query(Todo).filter(Todo.title == title).count() == 0
