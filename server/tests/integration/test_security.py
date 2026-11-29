import pytest
from fastapi.testclient import TestClient

from app.models.todo import Todo
from app.schemas.todo import TodoCreate
from app.services.todo import TodoService

ALLOWED_ORIGIN = "http://localhost:5173"
DISALLOWED_ORIGIN = "https://untrusted.example"
SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
}


def test_allowed_origin_and_request_id_exposure(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"Origin": ALLOWED_ORIGIN, "X-Request-ID": "security-check"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-expose-headers"] == "X-Request-ID"
    assert response.headers["x-request-id"] == "security-check"
    assert "access-control-allow-credentials" not in response.headers
    for header_name, expected_value in SECURITY_HEADERS.items():
        assert response.headers[header_name] == expected_value


def test_disallowed_origin_preserves_normal_response(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": DISALLOWED_ORIGIN})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "access-control-allow-origin" not in response.headers
    for header_name, expected_value in SECURITY_HEADERS.items():
        assert response.headers[header_name] == expected_value


def test_cors_preflight_succeeds(client: TestClient) -> None:
    response = client.options(
        "/api/todos",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type, X-Request-ID",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert "POST" in response.headers["access-control-allow-methods"]
    allowed_headers = response.headers["access-control-allow-headers"].lower()
    assert "content-type" in allowed_headers
    assert "x-request-id" in allowed_headers
    assert response.headers["access-control-max-age"] == "600"
    assert response.headers["x-request-id"]
    for header_name, expected_value in SECURITY_HEADERS.items():
        assert response.headers[header_name] == expected_value


def test_framework_error_preserves_security_headers(client: TestClient) -> None:
    response = client.get("/missing", headers={"Origin": ALLOWED_ORIGIN})

    assert response.status_code == 404
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    for header_name, expected_value in SECURITY_HEADERS.items():
        assert response.headers[header_name] == expected_value


def test_unexpected_error_preserves_cors_and_security_headers(
    client_no_raise: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_create(self: TodoService, data: TodoCreate) -> Todo:
        raise RuntimeError("unexpected failure")

    monkeypatch.setattr(TodoService, "create_todo", fail_create)
    response = client_no_raise.post(
        "/api/todos",
        headers={"Origin": ALLOWED_ORIGIN},
        json={"title": "Failure"},
    )

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-expose-headers"] == "X-Request-ID"
    assert response.headers["x-request-id"]
    assert "database password" not in response.text
    for header_name, expected_value in SECURITY_HEADERS.items():
        assert response.headers[header_name] == expected_value
