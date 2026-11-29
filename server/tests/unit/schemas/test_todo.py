import pytest
from pydantic import ValidationError

from app.schemas.todo import TodoCreate, TodoListQuery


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
