from app.core.exceptions import ApplicationError


def test_application_error_defaults_are_preserved() -> None:
    error = ApplicationError("Bad request", 400)

    assert str(error) == "Bad request"
    assert error.message == "Bad request"
    assert error.status_code == 400
    assert error.error_code == "400"
    assert error.is_custom_error is False


def test_application_error_accepts_explicit_code_and_custom_semantics() -> None:
    error = ApplicationError(
        "Safe message",
        422,
        error_code="TODO_INVALID",
        is_custom_error=True,
    )

    assert error.error_code == "TODO_INVALID"
    assert error.is_custom_error is True
