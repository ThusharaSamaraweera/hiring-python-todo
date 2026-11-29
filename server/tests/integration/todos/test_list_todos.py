from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.todo import Todo


def _seed_todos(db_session: Session, count: int = 3) -> list[Todo]:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    todos = [
        Todo(
            title=f"TODO {index}",
            description=None if index == 0 else f"Description {index}",
            done=index == 1,
            created_at=base + timedelta(days=index),
            updated_at=base + timedelta(days=index),
        )
        for index in range(count)
    ]
    db_session.add_all(todos)
    db_session.flush()
    return todos


def test_list_todos_uses_default_pagination_and_newest_order(
    client: TestClient,
    db_session: Session,
) -> None:
    todos = _seed_todos(db_session, count=12)

    response = client.get("/api/todos")

    assert response.status_code == 200
    envelope = response.json()
    items = envelope["data"]["items"]
    assert envelope["status"] == "success"
    assert envelope["statusCode"] == 200
    assert len(items) == 10
    assert [UUID(item["id"]) for item in items] == [todo.id for todo in reversed(todos[-10:])]
    assert items[0]["description"] == "Description 11"
    assert datetime.fromisoformat(items[0]["created_at"]).utcoffset() == timedelta(0)
    assert envelope["data"]["pagination"] == {
        "page": 1,
        "limit": 10,
        "totalItems": 12,
        "totalPages": 2,
    }


def test_list_todos_returns_explicit_pages_without_overlap(
    client: TestClient,
    db_session: Session,
) -> None:
    todos = _seed_todos(db_session, count=5)

    first_page = client.get("/api/todos", params={"page": 1, "limit": 2})
    second_page = client.get("/api/todos", params={"page": 2, "limit": 2})
    final_page = client.get("/api/todos", params={"page": 3, "limit": 2})

    first_ids = [UUID(item["id"]) for item in first_page.json()["data"]["items"]]
    second_ids = [UUID(item["id"]) for item in second_page.json()["data"]["items"]]
    final_body = final_page.json()
    assert first_page.status_code == 200
    assert second_page.status_code == 200
    assert final_page.status_code == 200
    assert len(first_ids) == 2
    assert len(second_ids) == 2
    assert set(first_ids).isdisjoint(second_ids)
    assert set(first_ids + second_ids) <= {todo.id for todo in todos}
    assert len(final_body["data"]["items"]) == 1
    assert final_body["data"]["pagination"] == {
        "page": 3,
        "limit": 2,
        "totalItems": 5,
        "totalPages": 3,
    }


def test_list_todos_filters_and_counts_matching_records(
    client: TestClient,
    db_session: Session,
) -> None:
    _seed_todos(db_session, count=3)

    response = client.get(
        "/api/todos",
        params={"done": "false", "limit": 1},
    )

    body = response.json()
    assert response.status_code == 200
    assert len(body["data"]["items"]) == 1
    assert all(item["done"] is False for item in body["data"]["items"])
    assert body["data"]["pagination"] == {
        "page": 1,
        "limit": 1,
        "totalItems": 2,
        "totalPages": 2,
    }


def test_list_todos_returns_empty_page_for_empty_dataset(
    client: TestClient,
) -> None:
    response = client.get("/api/todos")

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["items"] == []
    assert body["data"]["pagination"] == {
        "page": 1,
        "limit": 10,
        "totalItems": 0,
        "totalPages": 0,
    }


def test_list_todos_preserves_out_of_range_page_metadata(
    client: TestClient,
    db_session: Session,
) -> None:
    _seed_todos(db_session, count=3)

    response = client.get("/api/todos", params={"page": 4, "limit": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["items"] == []
    assert body["data"]["pagination"] == {
        "page": 4,
        "limit": 2,
        "totalItems": 3,
        "totalPages": 2,
    }


def test_list_todos_supports_all_sort_modes(
    client: TestClient,
    db_session: Session,
) -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    oldest = Todo(
        title="Oldest",
        created_at=base,
        updated_at=base + timedelta(days=4),
    )
    middle = Todo(
        title="Middle",
        created_at=base + timedelta(days=1),
        updated_at=base + timedelta(days=2),
    )
    newest = Todo(
        title="Newest",
        created_at=base + timedelta(days=2),
        updated_at=base + timedelta(days=1),
    )
    db_session.add_all([oldest, middle, newest])
    db_session.flush()

    newest_response = client.get("/api/todos")
    oldest_response = client.get("/api/todos", params={"sort": "oldest"})
    modified_response = client.get(
        "/api/todos",
        params={"sort": "recentlyModified"},
    )

    assert [item["title"] for item in newest_response.json()["data"]["items"]] == [
        "Newest",
        "Middle",
        "Oldest",
    ]
    assert [item["title"] for item in oldest_response.json()["data"]["items"]] == [
        "Oldest",
        "Middle",
        "Newest",
    ]
    assert [item["title"] for item in modified_response.json()["data"]["items"]] == [
        "Oldest",
        "Middle",
        "Newest",
    ]


@pytest.mark.parametrize(
    ("parameter", "value", "field"),
    [
        ("page", "0", "query.page"),
        ("page", "-1", "query.page"),
        ("page", "invalid", "query.page"),
        ("limit", "0", "query.limit"),
        ("limit", "-1", "query.limit"),
        ("limit", "101", "query.limit"),
        ("limit", "invalid", "query.limit"),
        ("sort", "invalid", "query.sort"),
        ("done", "invalid", "query.done"),
    ],
)
def test_list_todos_rejects_invalid_query_parameters(
    client: TestClient,
    parameter: str,
    value: str,
    field: str,
) -> None:
    response = client.get("/api/todos", params={parameter: value})

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errorCode"] == "422"
    assert body["isCustomError"] is False
    assert body["errors"][0]["field"] == field


def test_list_todos_accepts_maximum_limit(client: TestClient) -> None:
    response = client.get("/api/todos", params={"limit": 100})

    assert response.status_code == 200
    assert response.json()["data"]["pagination"]["limit"] == 100


@pytest.mark.parametrize(
    ("search", "expected_titles"),
    [
        ("meeting", {"Team Meeting", "Planning"}),
        ("ROADMAP", {"Team Meeting"}),
        ("  meet  ", {"Team Meeting", "Planning"}),
    ],
)
def test_list_todos_searches_title_and_description(
    client: TestClient,
    db_session: Session,
    search: str,
    expected_titles: set[str],
) -> None:
    db_session.add_all(
        [
            Todo(title="Team Meeting", description="Discuss roadmap"),
            Todo(title="Planning", description="MEETING notes"),
            Todo(title="Unrelated", description=None),
        ],
    )
    db_session.flush()

    response = client.get("/api/todos", params={"search": search})

    assert response.status_code == 200
    body = response.json()
    assert {item["title"] for item in body["data"]["items"]} == expected_titles
    assert body["data"]["pagination"]["totalItems"] == len(expected_titles)


@pytest.mark.parametrize("search", ["", "   "])
def test_list_todos_empty_search_does_not_filter(
    client: TestClient,
    db_session: Session,
    search: str,
) -> None:
    db_session.add_all([Todo(title="First result"), Todo(title="Second result")])
    db_session.flush()

    response = client.get("/api/todos", params={"search": search})

    assert response.status_code == 200
    assert len(response.json()["data"]["items"]) == 2
    assert response.json()["data"]["pagination"]["totalItems"] == 2


@pytest.mark.parametrize(
    ("search", "expected_title"),
    [("%", "100% complete"), ("_", "file_name"), ("/", "path/value")],
)
def test_list_todos_search_treats_wildcards_as_literals(
    client: TestClient,
    db_session: Session,
    search: str,
    expected_title: str,
) -> None:
    db_session.add_all(
        [
            Todo(title="100% complete"),
            Todo(title="100 percent complete"),
            Todo(title="file_name"),
            Todo(title="filename"),
            Todo(title="path/value"),
            Todo(title="pathXvalue"),
        ],
    )
    db_session.flush()

    response = client.get("/api/todos", params={"search": search})

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["data"]["items"]] == [expected_title]


def test_list_todos_search_returns_empty_result(client: TestClient) -> None:
    response = client.get("/api/todos", params={"search": "no-match"})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["items"] == []
    assert body["data"]["pagination"]["totalItems"] == 0
    assert body["data"]["pagination"]["totalPages"] == 0


def test_list_todos_search_count_applies_before_pagination(
    client: TestClient,
    db_session: Session,
) -> None:
    db_session.add_all(
        [Todo(title=f"Meeting {index}") for index in range(3)] + [Todo(title="Unrelated")],
    )
    db_session.flush()

    response = client.get(
        "/api/todos",
        params={"search": "meeting", "page": 2, "limit": 2},
    )

    body = response.json()
    assert response.status_code == 200
    assert len(body["data"]["items"]) == 1
    assert body["data"]["pagination"] == {
        "page": 2,
        "limit": 2,
        "totalItems": 3,
        "totalPages": 2,
    }


def test_list_todos_combines_search_filter_sorting_and_pagination(
    client: TestClient,
    db_session: Session,
) -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    pending_old = Todo(
        title="Meeting old",
        done=False,
        created_at=base,
        updated_at=base + timedelta(days=1),
    )
    pending_description = Todo(
        title="Planning",
        description="MEETING notes",
        done=False,
        created_at=base + timedelta(days=1),
        updated_at=base + timedelta(days=3),
    )
    pending_title = Todo(
        title="Meeting latest",
        done=False,
        created_at=base + timedelta(days=2),
        updated_at=base + timedelta(days=2),
    )
    completed = Todo(
        title="Completed meeting",
        done=True,
        created_at=base + timedelta(days=3),
        updated_at=base + timedelta(days=4),
    )
    unrelated = Todo(
        title="Unrelated pending",
        done=False,
        created_at=base + timedelta(days=4),
        updated_at=base + timedelta(days=5),
    )
    db_session.add_all(
        [pending_old, pending_description, pending_title, completed, unrelated],
    )
    db_session.flush()

    response = client.get(
        "/api/todos",
        params={
            "done": "false",
            "page": 2,
            "limit": 2,
            "sort": "recentlyModified",
            "search": " meeting ",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert [UUID(item["id"]) for item in body["data"]["items"]] == [pending_old.id]
    assert body["data"]["pagination"] == {
        "page": 2,
        "limit": 2,
        "totalItems": 3,
        "totalPages": 2,
    }
