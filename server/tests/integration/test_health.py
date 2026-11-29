from uuid import UUID

from fastapi.testclient import TestClient


def test_health_endpoint_remains_available(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_valid_request_id_is_returned(client: TestClient) -> None:
    request_id = "phase-5.2_request.id"

    response = client.get("/health", headers={"X-Request-ID": request_id})

    assert response.headers["x-request-id"] == request_id


def test_invalid_request_id_is_replaced_with_uuid4(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "invalid id"})

    generated_id = UUID(response.headers["x-request-id"])
    assert generated_id.version == 4
