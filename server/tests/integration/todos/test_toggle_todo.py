from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.todo import Todo


def _seed_todo(db_session: Session, *, done: bool) -> Todo:
    todo = Todo(
        title="Toggle me",
        description="Description",
        done=done,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    db_session.add(todo)
    db_session.flush()
    db_session.refresh(todo)
    return todo


def test_toggle_pending_todo_to_completed(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session, done=False)
    original_id = todo.id
    original_created_at = todo.created_at
    original_title = todo.title
    original_description = todo.description
    original_updated_at = todo.updated_at

    response = client.patch(f"/api/todos/{todo.id}/done")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["statusCode"] == 200
    assert body["data"]["id"] == str(original_id)
    assert body["data"]["done"] is True
    assert body["data"]["title"] == original_title
    assert body["data"]["description"] == original_description
    assert datetime.fromisoformat(body["data"]["created_at"]) == original_created_at
    assert datetime.fromisoformat(body["data"]["updated_at"]) > original_updated_at
    updated_at = datetime.fromisoformat(body["data"]["updated_at"])
    assert updated_at.utcoffset() == timedelta(0)

    db_session.expire_all()
    persisted = db_session.get(Todo, original_id)
    assert persisted is not None
    assert persisted.done is True
    assert persisted.title == original_title
    assert persisted.description == original_description
    assert persisted.created_at == original_created_at


def test_toggle_completed_todo_to_pending(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session, done=True)

    response = client.patch(f"/api/todos/{todo.id}/done")

    assert response.status_code == 200
    assert response.json()["data"]["done"] is False
    db_session.expire_all()
    persisted = db_session.get(Todo, todo.id)
    assert persisted is not None
    assert persisted.done is False


def test_repeated_toggles_are_non_idempotent(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session, done=False)

    first_response = client.patch(f"/api/todos/{todo.id}/done")
    second_response = client.patch(f"/api/todos/{todo.id}/done")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert first_response.json()["data"]["done"] is True
    assert second_response.json()["data"]["done"] is False
    db_session.expire_all()
    persisted = db_session.get(Todo, todo.id)
    assert persisted is not None
    assert persisted.done is False


def test_toggle_returns_not_found_for_unknown_todo(client: TestClient) -> None:
    response = client.patch(f"/api/todos/{uuid4()}/done")

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "statusCode": 404,
        "message": "TODO not found",
        "errorCode": "404",
        "isCustomError": False,
    }


def test_toggle_rejects_invalid_uuid(client: TestClient) -> None:
    response = client.patch("/api/todos/not-a-uuid/done")

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errors"][0]["field"] == "path.todo_id"
