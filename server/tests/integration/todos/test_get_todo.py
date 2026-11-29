from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.todo import Todo


def test_get_todo_returns_existing_todo(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = Todo(
        title="Learn FastAPI",
        description=None,
        done=False,
    )
    db_session.add(todo)
    db_session.flush()
    db_session.refresh(todo)
    original_updated_at = todo.updated_at

    response = client.get(f"/api/todos/{todo.id}")

    assert response.status_code == 200
    envelope = response.json()
    body = envelope["data"]
    assert envelope["status"] == "success"
    assert envelope["statusCode"] == 200
    assert UUID(body["id"]) == todo.id
    assert body["title"] == "Learn FastAPI"
    assert body["description"] is None
    assert body["done"] is False
    assert datetime.fromisoformat(body["created_at"]).utcoffset() == timedelta(0)
    assert datetime.fromisoformat(body["updated_at"]).utcoffset() == timedelta(0)
    assert todo.updated_at == original_updated_at


def test_get_todo_returns_not_found_for_unknown_todo(client: TestClient) -> None:
    response = client.get(f"/api/todos/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "statusCode": 404,
        "message": "TODO not found",
        "errorCode": "404",
        "isCustomError": False,
    }


def test_get_todo_rejects_invalid_uuid(client: TestClient) -> None:
    response = client.get("/api/todos/not-a-uuid")

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errorCode"] == "422"
    assert body["isCustomError"] is False
    assert body["errors"][0]["field"] == "path.todo_id"
