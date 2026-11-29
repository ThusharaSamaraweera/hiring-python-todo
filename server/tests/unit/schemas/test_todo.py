import pytest
from pydantic import ValidationError

from app.schemas.todo import TodoCreate, TodoListQuery, TodoUpdate


def test_valid_todo_create_is_accepted() -> None:
    todo = TodoCreate(title="Buy milk", description="Use oat milk")

    assert todo.title == "Buy milk"
    assert todo.description == "Use oat milk"


def test_title_whitespace_is_removed() -> None:
    todo = TodoCreate(title="  Buy milk  ")

    assert todo.title == "Buy milk"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": None},
        {"title": ""},
        {"title": "   "},
    ],
)
def test_invalid_title_values_are_rejected(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        TodoCreate.model_validate(payload)


def test_two_hundred_character_title_is_accepted() -> None:
    todo = TodoCreate(title="x" * 200)

    assert len(todo.title) == 200


@pytest.mark.parametrize("title", ["x" * 201, f"  {'x' * 201}  "])
def test_title_over_limit_after_trimming_is_rejected(title: str) -> None:
    with pytest.raises(ValidationError):
        TodoCreate(title=title)


def test_description_is_optional_and_defaults_to_none() -> None:
    todo = TodoCreate(title="Buy milk")

    assert todo.description is None


def test_explicit_null_description_is_preserved() -> None:
    todo = TodoCreate(title="Buy milk", description=None)

    assert todo.description is None


def test_empty_description_is_preserved() -> None:
    todo = TodoCreate(title="Buy milk", description="")

    assert todo.description == ""


def test_one_thousand_character_description_is_accepted() -> None:
    todo = TodoCreate(title="Buy milk", description="x" * 1000)

    assert todo.description is not None
    assert len(todo.description) == 1000


def test_description_over_one_thousand_characters_is_rejected() -> None:
    with pytest.raises(ValidationError):
        TodoCreate(title="Buy milk", description="x" * 1001)


@pytest.mark.parametrize(
    ("search", "expected"),
    [
        (None, None),
        ("", None),
        ("   ", None),
        ("  Team Meeting  ", "Team Meeting"),
        ("  Team   Meeting  ", "Team   Meeting"),
        ("  ROADMAP  ", "ROADMAP"),
    ],
)
def test_list_search_is_normalized(search: str | None, expected: str | None) -> None:
    query = TodoListQuery(search=search)

    assert query.search == expected


@pytest.mark.parametrize(
    ("payload", "fields_set"),
    [
        ({"title": "Updated"}, {"title"}),
        ({"description": "Updated description"}, {"description"}),
        (
            {"title": "Updated", "description": "Updated description"},
            {"title", "description"},
        ),
        ({"description": None}, {"description"}),
        ({"description": ""}, {"description"}),
    ],
)
def test_todo_update_accepts_supported_partial_payloads(
    payload: dict[str, str | None],
    fields_set: set[str],
) -> None:
    update = TodoUpdate.model_validate(payload)

    assert update.model_fields_set == fields_set


def test_todo_update_trims_title() -> None:
    update = TodoUpdate(title="  Updated title  ")

    assert update.title == "Updated title"


def test_todo_update_accepts_length_boundaries() -> None:
    update = TodoUpdate(title="x" * 200, description="x" * 1000)

    assert len(update.title or "") == 200
    assert len(update.description or "") == 1000


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"unknown": "value"},
        {"title": None},
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 201},
        {"description": "x" * 1001},
    ],
)
def test_todo_update_rejects_invalid_payloads(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        TodoUpdate.model_validate(payload)
