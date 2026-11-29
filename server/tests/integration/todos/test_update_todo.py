from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.repositories.todo import TodoRepository


def _seed_todo(db_session: Session) -> Todo:
    todo = Todo(
        title="Original title",
        description="Original description",
        done=False,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    db_session.add(todo)
    db_session.flush()
    db_session.refresh(todo)
    return todo


def test_update_title_only_preserves_description_and_immutable_fields(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session)
    original_id = todo.id
    original_created_at = todo.created_at
    original_updated_at = todo.updated_at

    response = client.put(f"/api/todos/{todo.id}", json={"title": "Updated title"})

    assert response.status_code == 200
    envelope = response.json()
    body = envelope["data"]
    assert envelope["status"] == "success"
    assert envelope["statusCode"] == 200
    assert body["id"] == str(original_id)
    assert body["title"] == "Updated title"
    assert body["description"] == "Original description"
    assert body["done"] is False
    assert datetime.fromisoformat(body["created_at"]) == original_created_at
    assert datetime.fromisoformat(body["updated_at"]) > original_updated_at

    db_session.refresh(todo)
    assert todo.title == "Updated title"
    assert todo.description == "Original description"
    assert todo.id == original_id
    assert todo.created_at == original_created_at


def test_update_description_only_preserves_title(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session)

    response = client.put(
        f"/api/todos/{todo.id}",
        json={"description": "Updated description"},
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["title"] == "Original title"
    assert body["description"] == "Updated description"
    db_session.refresh(todo)
    assert todo.title == "Original title"
    assert todo.description == "Updated description"


def test_update_both_fields_persists_changes(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session)

    response = client.put(
        f"/api/todos/{todo.id}",
        json={"title": "New title", "description": "New description"},
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["title"] == "New title"
    assert body["description"] == "New description"
    db_session.refresh(todo)
    assert todo.title == "New title"
    assert todo.description == "New description"


def test_update_can_clear_description(client: TestClient, db_session: Session) -> None:
    todo = _seed_todo(db_session)

    response = client.put(
        f"/api/todos/{todo.id}",
        json={"description": None},
    )

    assert response.status_code == 200
    assert response.json()["data"]["description"] is None
    db_session.refresh(todo)
    assert todo.description is None


def test_update_preserves_empty_description(client: TestClient, db_session: Session) -> None:
    todo = _seed_todo(db_session)

    response = client.put(
        f"/api/todos/{todo.id}",
        json={"description": ""},
    )

    assert response.status_code == 200
    assert response.json()["data"]["description"] == ""
    db_session.refresh(todo)
    assert todo.description == ""


def test_update_unchanged_value_still_updates_timestamp(
    client: TestClient,
    db_session: Session,
) -> None:
    todo = _seed_todo(db_session)
    original_updated_at = todo.updated_at

    response = client.put(
        f"/api/todos/{todo.id}",
        json={"title": "Original title"},
    )

    assert response.status_code == 200
    assert datetime.fromisoformat(response.json()["data"]["updated_at"]) > original_updated_at


def test_update_ignores_immutable_fields(client: TestClient, db_session: Session) -> None:
    todo = _seed_todo(db_session)
    original_id = todo.id
    original_created_at = todo.created_at

    response = client.put(
        f"/api/todos/{todo.id}",
        json={
            "title": "Updated title",
            "id": str(uuid4()),
            "done": True,
            "created_at": "2030-01-01T00:00:00Z",
            "updated_at": "2030-01-01T00:00:00Z",
        },
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["id"] == str(original_id)
    assert body["done"] is False
    assert datetime.fromisoformat(body["created_at"]) == original_created_at


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": None},
        {"title": "   "},
        {"title": "x" * 201},
        {"description": "x" * 1001},
    ],
)
def test_invalid_updates_return_422_without_changes(
    client: TestClient,
    db_session: Session,
    payload: dict[str, object],
) -> None:
    todo = _seed_todo(db_session)
    original_title = todo.title
    original_description = todo.description
    original_updated_at = todo.updated_at

    response = client.put(f"/api/todos/{todo.id}", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    db_session.refresh(todo)
    assert todo.title == original_title
    assert todo.description == original_description
    assert todo.updated_at == original_updated_at


def test_update_returns_not_found_for_unknown_todo(client: TestClient) -> None:
    response = client.put(
        f"/api/todos/{uuid4()}",
        json={"title": "Updated title"},
    )

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "statusCode": 404,
        "message": "TODO not found",
        "errorCode": "404",
        "isCustomError": False,
    }


def test_update_rejects_invalid_uuid(client: TestClient) -> None:
    response = client.put(
        "/api/todos/not-a-uuid",
        json={"title": "Updated title"},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errors"][0]["field"] == "path.todo_id"


def test_update_failure_rolls_back_partial_mutation(
    client_no_raise: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    todo = _seed_todo(db_session)

    def fail_update(
        self: TodoRepository,
        entity: Todo,
        *,
        title: str | None = None,
        description: str | None = None,
        description_provided: bool = False,
    ) -> Todo:
        entity.title = title or entity.title
        self.session.flush()
        raise RuntimeError("forced update failure")

    monkeypatch.setattr(TodoRepository, "update", fail_update)

    response = client_no_raise.put(
        f"/api/todos/{todo.id}",
        json={"title": "Should roll back"},
    )

    assert response.status_code == 500
    assert response.json()["message"] == "Internal server error"
    persisted = db_session.get(Todo, todo.id)
    assert persisted is None
