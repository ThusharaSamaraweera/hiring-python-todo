from datetime import datetime, timedelta
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.models.todo import Todo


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
    assert response.json()["detail"]
    assert after_count == before_count
