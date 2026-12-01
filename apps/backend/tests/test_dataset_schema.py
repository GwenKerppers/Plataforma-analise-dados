import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.datasets.models import Dataset, DatasetColumn, DatasetVersion
from app.modules.users.models import User


def make_user(db: Session, email: str = "ana@exemplo.com") -> User:
    user = User(email=email, password_hash="hash-de-teste", full_name="Ana")
    db.add(user)
    db.flush()
    return user


def make_dataset(db: Session, owner: User, name: str = "Vendas") -> Dataset:
    dataset = Dataset(owner_id=owner.id, name=name)
    db.add(dataset)
    db.flush()
    return dataset


def make_version(db: Session, dataset: Dataset, number: int = 1, **overrides) -> DatasetVersion:
    values = {
        "dataset_id": dataset.id,
        "version_number": number,
        "original_filename": "vendas.csv",
        "storage_key_original": f"datasets/{dataset.id}/{uuid.uuid4().hex}/original",
        "file_hash_sha256": "a" * 64,
        "size_bytes": 10,
        **overrides,
    }
    version = DatasetVersion(**values)
    db.add(version)
    db.flush()
    return version


def make_column(db: Session, version: DatasetVersion, position: int = 0, **overrides):
    values = {
        "version_id": version.id,
        "position": position,
        "name": f"coluna_{position}",
        "original_name": f"Coluna {position}",
        "inferred_type": "string",
        **overrides,
    }
    column = DatasetColumn(**values)
    db.add(column)
    db.flush()
    return column


# ---------- datasets ----------


def test_dataset_name_is_unique_per_owner(db: Session):
    owner = make_user(db)
    make_dataset(db, owner, "Vendas")
    db.add(Dataset(owner_id=owner.id, name="Vendas"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_dataset_name_is_allowed_for_different_owners(db: Session):
    make_dataset(db, make_user(db, "ana@exemplo.com"), "Vendas")
    make_dataset(db, make_user(db, "bruno@exemplo.com"), "Vendas")  # não deve falhar


# ---------- versões ----------


def test_version_defaults(db: Session):
    version = make_version(db, make_dataset(db, make_user(db)))
    db.refresh(version)
    assert version.status == "PENDING_CONFIRMATION"
    assert version.row_count is None and version.storage_key_parquet is None
    assert version.created_at is not None


def test_version_number_is_unique_per_dataset(db: Session):
    dataset = make_dataset(db, make_user(db))
    make_version(db, dataset, 1)
    with pytest.raises(IntegrityError):
        make_version(db, dataset, 1)


def test_version_number_must_be_positive(db: Session):
    with pytest.raises(IntegrityError):
        make_version(db, make_dataset(db, make_user(db)), 0)


def test_size_cannot_be_negative(db: Session):
    with pytest.raises(IntegrityError):
        make_version(db, make_dataset(db, make_user(db)), size_bytes=-1)


def test_status_must_be_known(db: Session):
    with pytest.raises(IntegrityError):
        make_version(db, make_dataset(db, make_user(db)), status="QUALQUER")


def test_ready_version_requires_complete_results(db: Session):
    dataset = make_dataset(db, make_user(db))
    with pytest.raises(IntegrityError):
        make_version(db, dataset, 1, status="READY")  # sem Parquet nem contagens


def test_ready_version_with_complete_results_is_accepted(db: Session):
    dataset = make_dataset(db, make_user(db))
    version = make_version(
        db,
        dataset,
        1,
        status="READY",
        storage_key_parquet=f"datasets/{dataset.id}/1/data.parquet",
        row_count=10,
        column_count=2,
    )
    assert version.status == "READY"


def test_storage_keys_cannot_repeat(db: Session):
    dataset = make_dataset(db, make_user(db))
    make_version(db, dataset, 1, storage_key_original="datasets/x/original")
    with pytest.raises(IntegrityError):
        make_version(db, dataset, 2, storage_key_original="datasets/x/original")


# ---------- colunas ----------


def test_column_position_is_unique_per_version(db: Session):
    version = make_version(db, make_dataset(db, make_user(db)))
    make_column(db, version, 0)
    with pytest.raises(IntegrityError):
        make_column(db, version, 0, name="outro_nome")


def test_column_name_is_unique_per_version(db: Session):
    version = make_version(db, make_dataset(db, make_user(db)))
    make_column(db, version, 0, name="valor")
    with pytest.raises(IntegrityError):
        make_column(db, version, 1, name="valor")


def test_column_type_must_be_known(db: Session):
    version = make_version(db, make_dataset(db, make_user(db)))
    with pytest.raises(IntegrityError):
        make_column(db, version, 0, inferred_type="decimal")


def test_negative_column_position_is_rejected(db: Session):
    version = make_version(db, make_dataset(db, make_user(db)))
    with pytest.raises(IntegrityError):
        make_column(db, version, -1)


# ---------- cascata ----------


def test_deleting_a_dataset_removes_versions_and_columns(db: Session):
    dataset = make_dataset(db, make_user(db))
    make_column(db, make_version(db, dataset), 0)

    db.delete(dataset)
    db.flush()

    assert db.scalar(select(func.count()).select_from(DatasetVersion)) == 0
    assert db.scalar(select(func.count()).select_from(DatasetColumn)) == 0


def test_deleting_a_user_removes_their_datasets(db: Session):
    owner = make_user(db)
    make_version(db, make_dataset(db, owner))

    db.delete(owner)
    db.flush()

    assert db.scalar(select(func.count()).select_from(Dataset)) == 0
    assert db.scalar(select(func.count()).select_from(DatasetVersion)) == 0
