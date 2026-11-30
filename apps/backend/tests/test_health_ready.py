from fastapi.testclient import TestClient

from app.infrastructure.storage import S3Storage, get_storage
from app.main import app


def test_ready_when_all_dependencies_are_up(client: TestClient, storage: S3Storage):
    app.dependency_overrides[get_storage] = lambda: storage

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "checks": {"database": "ok", "redis": "ok", "storage": "ok"},
    }


def test_ready_is_degraded_when_storage_is_down(client: TestClient):
    dead = S3Storage.create(
        endpoint_url="http://127.0.0.1:1",
        bucket="qualquer",
        access_key="abc",
        secret_key="12345678",
        region="us-east-1",
        connect_timeout=1,
        max_attempts=1,
    )
    app.dependency_overrides[get_storage] = lambda: dead

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["storage"] == "error"
    assert body["checks"]["database"] == "ok"
