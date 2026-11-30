from fastapi.testclient import TestClient

from app.main import app

PASSWORD = "senha-bem-longa-123"


def sign_in(email: str, name: str) -> tuple[TestClient, dict[str, str]]:
    client = TestClient(app)
    created = client.post(
        "/api/v1/auth/register", json={"email": email, "password": PASSWORD, "full_name": name}
    )
    assert created.status_code == 201
    token = client.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    ).json()["access_token"]
    return client, {"Authorization": f"Bearer {token}"}


def test_update_name(client: TestClient):
    ana, headers = sign_in("ana@exemplo.com", "Ana")
    response = ana.patch("/api/v1/users/me", headers=headers, json={"full_name": "  Ana Souza  "})

    assert response.status_code == 200
    assert response.json()["full_name"] == "Ana Souza"
    assert ana.get("/api/v1/users/me", headers=headers).json()["full_name"] == "Ana Souza"


def test_email_cannot_be_changed(client: TestClient):
    ana, headers = sign_in("ana@exemplo.com", "Ana")
    response = ana.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Ana", "email": "outro@exemplo.com"},
    )
    assert response.status_code == 422
    assert ana.get("/api/v1/users/me", headers=headers).json()["email"] == "ana@exemplo.com"


def test_empty_name_is_rejected(client: TestClient):
    ana, headers = sign_in("ana@exemplo.com", "Ana")
    response = ana.patch("/api/v1/users/me", headers=headers, json={"full_name": "   "})
    assert response.status_code == 422


def test_update_requires_authentication(client: TestClient):
    assert client.patch("/api/v1/users/me", json={"full_name": "X"}).status_code == 401


def test_update_only_affects_the_caller(client: TestClient):
    ana, ana_headers = sign_in("ana@exemplo.com", "Ana")
    bruno, bruno_headers = sign_in("bruno@exemplo.com", "Bruno")

    ana.patch("/api/v1/users/me", headers=ana_headers, json={"full_name": "Ana Nova"})

    assert bruno.get("/api/v1/users/me", headers=bruno_headers).json()["full_name"] == "Bruno"
