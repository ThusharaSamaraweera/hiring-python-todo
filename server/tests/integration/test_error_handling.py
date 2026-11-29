import pytest
from fastapi.testclient import TestClient

from app.models.todo import Todo
from app.schemas.todo import TodoCreate
from app.services.todo import TodoService


def test_unknown_route_returns_standard_error(client: TestClient) -> None:
    response = client.get("/api/unknown")

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "statusCode": 404,
        "message": "Not Found",
        "errorCode": "404",
        "isCustomError": False,
    }


def test_unsupported_method_preserves_allow_header(client: TestClient) -> None:
    response = client.post("/health")

    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert response.json() == {
        "status": "error",
        "statusCode": 405,
        "message": "Method Not Allowed",
        "errorCode": "405",
        "isCustomError": False,
    }


def test_malformed_json_returns_safe_validation_error(client: TestClient) -> None:
    response = client.post(
        "/api/todos",
        content="{",
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["statusCode"] == 422
    assert body["message"] == "Request validation failed"
    assert body["errors"] == [{"field": "1", "message": "Malformed JSON request."}]


def test_non_string_http_detail_is_sanitized(
    client_http_exception: TestClient,
) -> None:
    response = client_http_exception.post("/api/todos", json={"title": "Failure"})

    assert response.status_code == 418
    assert response.headers["x-test-header"] == "preserved"
    assert response.json() == {
        "status": "error",
        "statusCode": 418,
        "message": "Request failed",
        "errorCode": "418",
        "isCustomError": False,
    }
    assert "sensitive detail" not in response.text


def test_unexpected_exception_returns_safe_server_error(
    client_no_raise: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_create(self: TodoService, data: TodoCreate) -> Todo:
        raise RuntimeError("database password must not be exposed")

    monkeypatch.setattr(TodoService, "create_todo", fail_create)

    response = client_no_raise.post("/api/todos", json={"title": "Failure"})

    assert response.status_code == 500
    assert response.json() == {
        "status": "error",
        "statusCode": 500,
        "message": "Internal server error",
        "errorCode": "500",
        "isCustomError": False,
    }
    assert "database password" not in response.text


def test_openapi_documents_create_error_responses(client: TestClient) -> None:
    responses = client.get("/openapi.json").json()["paths"]["/api/todos"]["post"]["responses"]

    assert responses["201"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/ApiResponse_TodoResponse_"
    )
    assert responses["422"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/ErrorResponse"
    )
    assert responses["500"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/ErrorResponse"
    )


def test_openapi_documents_toggle_endpoint(client: TestClient) -> None:
    operation = client.get("/openapi.json").json()["paths"]["/api/todos/{todo_id}/done"]["patch"]
    assert operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/ApiResponse_TodoResponse_"
    )
    for status_code in ("404", "422", "500"):
        assert operation["responses"][status_code]["content"]["application/json"]["schema"][
            "$ref"
        ].endswith("/ErrorResponse")
    assert "requestBody" not in operation


def test_openapi_documents_delete_endpoint(client: TestClient) -> None:
    operation = client.get("/openapi.json").json()["paths"]["/api/todos/{todo_id}"]["delete"]
    assert "requestBody" not in operation
    assert "content" not in operation["responses"]["204"]
    for status_code in ("404", "422", "500"):
        assert operation["responses"][status_code]["content"]["application/json"]["schema"][
            "$ref"
        ].endswith("/ErrorResponse")
