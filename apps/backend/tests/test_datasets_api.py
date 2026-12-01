import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.infrastructure.storage import S3Storage, get_storage
from app.main import app
from app.modules.datasets.models import DatasetColumn, DatasetVersion

PASSWORD = "senha-bem-longa-123"
Headers = dict[str, str]


def sign_in(email: str) -> tuple[TestClient, Headers]:
    """Cria o usuário e devolve um cliente próprio (cookies separados) e o cabeçalho de acesso."""
    http = TestClient(app)
    created = http.post(
        "/api/v1/auth/register",
        json={"email": email, "password": PASSWORD, "full_name": email.split("@")[0]},
    )
    assert created.status_code == 201
    token = http.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    ).json()["access_token"]
    return http, {"Authorization": f"Bearer {token}"}


@pytest.fixture
def ana(client: TestClient):
    # `client` instala os overrides (banco de teste etc.); o usuário usa um cliente próprio.
    return sign_in("ana@exemplo.com")


@pytest.fixture
def bruno(client: TestClient):
    return sign_in("bruno@exemplo.com")


def create(user, name: str):
    http, headers = user
    return http.post("/api/v1/datasets", headers=headers, json={"name": name})


def add_version(db: Session, dataset_id: str, number: int = 1, **overrides) -> DatasetVersion:
    values = {
        "dataset_id": uuid.UUID(dataset_id),
        "version_number": number,
        "original_filename": "vendas.csv",
        "storage_key_original": f"datasets/{dataset_id}/v{number}/original",
        "file_hash_sha256": "b" * 64,
        "size_bytes": 123,
        **overrides,
    }
    version = DatasetVersion(**values)
    db.add(version)
    db.flush()
    return version


def dead_storage() -> S3Storage:
    return S3Storage.create(
        endpoint_url="http://127.0.0.1:1",
        bucket="qualquer",
        access_key="abc",
        secret_key="12345678",
        region="us-east-1",
        connect_timeout=1,
        max_attempts=1,
    )


# ---------- criar ----------


def test_create_dataset(ana):
    response = create(ana, "  Vendas 2024  ")
    body = response.json()
    assert response.status_code == 201
    assert body["name"] == "Vendas 2024"
    assert body["versions_count"] == 0
    assert uuid.UUID(body["id"])


def test_duplicate_name_conflicts_only_within_the_same_user(ana, bruno):
    assert create(ana, "Vendas").status_code == 201
    duplicate = create(ana, "Vendas")
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "conflict"
    assert create(bruno, "Vendas").status_code == 201


@pytest.mark.parametrize("name", ["", "   ", "x" * 201])
def test_create_rejects_invalid_names(ana, name: str):
    assert create(ana, name).status_code == 422


# ---------- listar ----------


def test_listing_is_paginated_and_sorted(ana):
    http, headers = ana
    for name in ["d3", "d1", "d5", "d2", "d4"]:
        create(ana, name)

    def page(number: int):
        response = http.get(
            "/api/v1/datasets",
            headers=headers,
            params={"page": number, "page_size": 2, "sort": "name", "order": "asc"},
        )
        assert response.status_code == 200
        return response.json()

    first, last, beyond = page(1), page(3), page(4)
    assert [item["name"] for item in first["items"]] == ["d1", "d2"]
    assert first["total"] == 5 and first["page"] == 1 and first["page_size"] == 2
    assert [item["name"] for item in last["items"]] == ["d5"]
    assert beyond["items"] == [] and beyond["total"] == 5


def test_listing_supports_descending_order(ana):
    http, headers = ana
    for name in ["a", "b", "c"]:
        create(ana, name)
    response = http.get(
        "/api/v1/datasets", headers=headers, params={"sort": "name", "order": "desc"}
    )
    assert [item["name"] for item in response.json()["items"]] == ["c", "b", "a"]


@pytest.mark.parametrize(
    "params",
    [{"page": 0}, {"page_size": 0}, {"page_size": 101}, {"sort": "id"}, {"order": "sideways"}],
)
def test_listing_validates_parameters(ana, params):
    http, headers = ana
    assert http.get("/api/v1/datasets", headers=headers, params=params).status_code == 422


def test_search_is_case_insensitive_substring(ana):
    http, headers = ana
    create(ana, "Vendas 2024")
    create(ana, "Compras")
    response = http.get("/api/v1/datasets", headers=headers, params={"q": "vendas"})
    assert [item["name"] for item in response.json()["items"]] == ["Vendas 2024"]
    assert response.json()["total"] == 1


def test_search_treats_percent_and_underscore_literally(ana):
    http, headers = ana
    for name in ["100%", "a_b", "axb", "cinquenta"]:
        create(ana, name)

    def names(query: str) -> list[str]:
        response = http.get("/api/v1/datasets", headers=headers, params={"q": query})
        return [item["name"] for item in response.json()["items"]]

    assert names("%") == ["100%"]
    assert names("a_b") == ["a_b"]


def test_listing_reports_the_versions_count(ana, db: Session):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    add_version(db, dataset_id, 1)
    add_version(db, dataset_id, 2)

    items = http.get("/api/v1/datasets", headers=headers).json()["items"]
    assert items[0]["versions_count"] == 2


# ---------- consultar, renomear ----------


def test_get_dataset(ana):
    http, headers = ana
    created = create(ana, "Vendas").json()
    response = http.get(f"/api/v1/datasets/{created['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Vendas"


def test_invalid_id_is_a_validation_error(ana):
    http, headers = ana
    assert http.get("/api/v1/datasets/nao-e-uuid", headers=headers).status_code == 422


def test_rename_dataset(ana):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    response = http.patch(
        f"/api/v1/datasets/{dataset_id}", headers=headers, json={"name": " Vendas 2025 "}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Vendas 2025"


def test_rename_to_the_same_name_is_not_a_conflict(ana):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    response = http.patch(
        f"/api/v1/datasets/{dataset_id}", headers=headers, json={"name": "Vendas"}
    )
    assert response.status_code == 200


def test_rename_to_an_existing_name_conflicts(ana):
    http, headers = ana
    create(ana, "Vendas")
    other_id = create(ana, "Compras").json()["id"]
    response = http.patch(
        f"/api/v1/datasets/{other_id}", headers=headers, json={"name": "Vendas"}
    )
    assert response.status_code == 409
    assert http.get(f"/api/v1/datasets/{other_id}", headers=headers).json()["name"] == "Compras"


def test_rename_rejects_invalid_names(ana):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    response = http.patch(f"/api/v1/datasets/{dataset_id}", headers=headers, json={"name": " "})
    assert response.status_code == 422


# ---------- excluir ----------


def test_delete_removes_dataset_and_only_its_storage_objects(
    ana, db: Session, storage: S3Storage
):
    http, headers = ana
    app.dependency_overrides[get_storage] = lambda: storage
    dataset_id = create(ana, "Vendas").json()["id"]
    add_version(db, dataset_id, 1)
    other_key = f"datasets/{uuid.uuid4()}/v1/original"  # objeto de OUTRO dataset
    storage.put_object(f"datasets/{dataset_id}/v1/original", b"dados")
    storage.put_object(f"datasets/{dataset_id}/v1/data.parquet", b"parquet")
    storage.put_object(other_key, b"intocado")

    try:
        assert http.delete(f"/api/v1/datasets/{dataset_id}", headers=headers).status_code == 204

        assert http.get(f"/api/v1/datasets/{dataset_id}", headers=headers).status_code == 404
        assert storage.list_keys(f"datasets/{dataset_id}/") == []
        assert storage.exists(other_key)
    finally:
        storage.delete_object(other_key)


def test_delete_is_blocked_while_a_version_is_processing(ana, db: Session, storage: S3Storage):
    http, headers = ana
    app.dependency_overrides[get_storage] = lambda: storage
    dataset_id = create(ana, "Vendas").json()["id"]
    add_version(db, dataset_id, 1, status="PROCESSING")
    key = f"datasets/{dataset_id}/v1/original"
    storage.put_object(key, b"dados")

    try:
        response = http.delete(f"/api/v1/datasets/{dataset_id}", headers=headers)

        assert response.status_code == 409
        assert http.get(f"/api/v1/datasets/{dataset_id}", headers=headers).status_code == 200
        assert storage.exists(key)
    finally:
        storage.delete_object(key)


def test_delete_keeps_the_dataset_when_storage_is_down(ana):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    app.dependency_overrides[get_storage] = dead_storage

    response = http.delete(f"/api/v1/datasets/{dataset_id}", headers=headers)

    assert response.status_code == 503
    assert response.json()["code"] == "storage_unavailable"
    assert http.get(f"/api/v1/datasets/{dataset_id}", headers=headers).status_code == 200


# ---------- versões ----------


def test_versions_are_listed_newest_first_without_storage_details(ana, db: Session):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    add_version(db, dataset_id, 1)
    add_version(db, dataset_id, 2)
    add_version(
        db,
        dataset_id,
        3,
        status="READY",
        storage_key_parquet=f"datasets/{dataset_id}/v3/data.parquet",
        row_count=50,
        column_count=4,
    )

    response = http.get(f"/api/v1/datasets/{dataset_id}/versions", headers=headers)

    versions = response.json()
    assert [v["version_number"] for v in versions] == [3, 2, 1]
    assert versions[0]["status"] == "READY" and versions[0]["row_count"] == 50
    assert versions[2]["status"] == "PENDING_CONFIRMATION"
    assert "storage_key" not in response.text
    assert "data.parquet" not in response.text  # o caminho interno não é exposto


def test_version_detail_lists_columns_in_order(ana, db: Session):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    version = add_version(db, dataset_id, 1)
    for position, name in [(1, "valor"), (0, "data")]:  # inseridas fora de ordem
        db.add(
            DatasetColumn(
                version_id=version.id,
                position=position,
                name=name,
                original_name=name.title(),
                inferred_type="string",
            )
        )
    db.flush()

    response = http.get(f"/api/v1/datasets/{dataset_id}/versions/1", headers=headers)

    body = response.json()
    assert response.status_code == 200
    assert body["version_number"] == 1
    assert [c["name"] for c in body["columns"]] == ["data", "valor"]
    assert body["columns"][0]["original_name"] == "Data"


def test_unknown_version_is_not_found(ana):
    http, headers = ana
    dataset_id = create(ana, "Vendas").json()["id"]
    response = http.get(f"/api/v1/datasets/{dataset_id}/versions/9", headers=headers)
    assert response.status_code == 404


# ---------- autenticação e isolamento ----------

FOREIGN_ROUTES = [
    ("GET", "/api/v1/datasets/{id}", None),
    ("PATCH", "/api/v1/datasets/{id}", {"name": "Invadido"}),
    ("DELETE", "/api/v1/datasets/{id}", None),
    ("GET", "/api/v1/datasets/{id}/versions", None),
    ("GET", "/api/v1/datasets/{id}/versions/1", None),
]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/datasets"),
        ("POST", "/api/v1/datasets"),
        *[(method, path.format(id=uuid.uuid4())) for method, path, _ in FOREIGN_ROUTES],
    ],
)
def test_dataset_routes_require_authentication(client: TestClient, method: str, path: str):
    response = client.request(method, path)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_listing_only_shows_own_datasets(ana, bruno):
    create(ana, "da-ana")
    create(bruno, "do-bruno-1")
    create(bruno, "do-bruno-2")

    http, headers = ana
    body = http.get("/api/v1/datasets", headers=headers).json()
    assert [item["name"] for item in body["items"]] == ["da-ana"]
    assert body["total"] == 1


@pytest.mark.parametrize(("method", "path", "payload"), FOREIGN_ROUTES)
def test_foreign_dataset_is_indistinguishable_from_a_missing_one(
    ana, bruno, db: Session, method: str, path: str, payload
):
    ana_dataset = create(ana, "da-ana").json()["id"]
    add_version(db, ana_dataset, 1)
    http, headers = bruno

    foreign = http.request(method, path.format(id=ana_dataset), headers=headers, json=payload)
    missing = http.request(method, path.format(id=uuid.uuid4()), headers=headers, json=payload)

    assert foreign.status_code == missing.status_code == 404
    assert foreign.json()["code"] == missing.json()["code"]
    assert foreign.json()["detail"] == missing.json()["detail"]


def test_failed_attacks_leave_the_owners_data_untouched(ana, bruno, storage: S3Storage):
    app.dependency_overrides[get_storage] = lambda: storage
    ana_http, ana_headers = ana
    bruno_http, bruno_headers = bruno
    dataset_id = create(ana, "da-ana").json()["id"]
    key = f"datasets/{dataset_id}/v1/original"
    storage.put_object(key, b"dados da ana")

    try:
        bruno_http.patch(
            f"/api/v1/datasets/{dataset_id}", headers=bruno_headers, json={"name": "roubado"}
        )
        bruno_http.delete(f"/api/v1/datasets/{dataset_id}", headers=bruno_headers)

        mine = ana_http.get(f"/api/v1/datasets/{dataset_id}", headers=ana_headers)
        assert mine.status_code == 200 and mine.json()["name"] == "da-ana"
        assert storage.get_bytes(key) == b"dados da ana"  # o storage da Ana não foi tocado
    finally:
        storage.delete_object(key)
