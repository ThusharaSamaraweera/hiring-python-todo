from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.todo import Todo


def _seed_todos(db_session: Session) -> tuple[Todo, Todo]:
    deleted = Todo(
        title="Delete this TODO",
        description="This record should be removed",
        done=False,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    unrelated = Todo(
        title="Keep this TODO",
        description="This record should remain",
        done=True,
        created_at=datetime(2026, 1, 3, tzinfo=UTC),
        updated_at=datetime(2026, 1, 4, tzinfo=UTC),
    )
    db_session.add_all([deleted, unrelated])
    db_session.flush()
    db_session.refresh(deleted)
    db_session.refresh(unrelated)
    return deleted, unrelated


def test_delete_todo_returns_empty_204_and_removes_only_target(
    client: TestClient,
    db_session: Session,
) -> None:
    deleted, unrelated = _seed_todos(db_session)

    response = client.delete(f"/api/todos/{deleted.id}")

    assert response.status_code == 204
    assert response.content == b""
    remaining_ids = set(db_session.scalars(select(Todo.id)).all())
    assert deleted.id not in remaining_ids
    assert unrelated.id in remaining_ids
    remaining = db_session.scalar(select(Todo).where(Todo.id == unrelated.id))
    assert remaining is not None
    assert remaining.title == "Keep this TODO"
    assert remaining.description == "This record should remain"
    assert remaining.done is True


def test_delete_todo_returns_not_found_when_repeated(
    client: TestClient,
    db_session: Session,
) -> None:
    deleted, _ = _seed_todos(db_session)

    first_response = client.delete(f"/api/todos/{deleted.id}")
    second_response = client.delete(f"/api/todos/{deleted.id}")

    assert first_response.status_code == 204
    assert first_response.content == b""
    assert second_response.status_code == 404
    assert second_response.json() == {
        "status": "error",
        "statusCode": 404,
        "message": "TODO not found",
        "errorCode": "404",
        "isCustomError": False,
    }


def test_delete_todo_returns_not_found_for_unknown_todo(client: TestClient) -> None:
    response = client.delete(f"/api/todos/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "statusCode": 404,
        "message": "TODO not found",
        "errorCode": "404",
        "isCustomError": False,
    }


def test_delete_todo_rejects_invalid_uuid(client: TestClient) -> None:
    response = client.delete("/api/todos/not-a-uuid")

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errors"][0]["field"] == "path.todo_id"
