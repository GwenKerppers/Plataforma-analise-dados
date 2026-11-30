import hashlib
import os
from pathlib import Path

import pytest

from app.infrastructure.storage import (
    ObjectNotFoundError,
    S3Storage,
    StorageError,
    wait_until_ready,
)

# ---------- sem servidor: lógica de espera e falhas de conexão ----------


class FlakyStorage:
    """Falha `failures` vezes e depois funciona; só implementa o que `wait_until_ready` usa."""

    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.calls = 0

    def ensure_bucket(self) -> None:
        self.calls += 1
        if self.calls <= self.failures:
            raise StorageError("ainda subindo")


def test_wait_until_ready_retries_until_it_works():
    flaky = FlakyStorage(failures=2)
    wait_until_ready(flaky, timeout_seconds=5, interval_seconds=0.01)  # type: ignore[arg-type]
    assert flaky.calls == 3


def test_wait_until_ready_gives_up_after_the_timeout():
    with pytest.raises(StorageError):
        wait_until_ready(
            FlakyStorage(failures=10_000),  # type: ignore[arg-type]
            timeout_seconds=0.05,
            interval_seconds=0.01,
        )


def test_unreachable_server_raises_storage_error_not_raw_botocore_errors():
    dead = S3Storage.create(
        endpoint_url="http://127.0.0.1:1",
        bucket="qualquer",
        access_key="abc",
        secret_key="12345678",
        region="us-east-1",
        connect_timeout=1,
        max_attempts=1,
    )
    with pytest.raises(StorageError):
        dead.put_object("k", b"x")
    with pytest.raises(StorageError):
        dead.ping()
    with pytest.raises(StorageError):
        dead.ensure_bucket()


# ---------- com servidor S3 real ----------


def test_ensure_bucket_is_idempotent(storage: S3Storage):
    storage.ensure_bucket()
    storage.ensure_bucket()
    storage.ping()


def test_put_and_get_roundtrip(storage: S3Storage, prefix: str):
    storage.put_object(f"{prefix}a.txt", "olá, mundo".encode(), content_type="text/plain")
    assert storage.get_bytes(f"{prefix}a.txt") == "olá, mundo".encode()


def test_get_missing_object_raises_not_found(storage: S3Storage, prefix: str):
    with pytest.raises(ObjectNotFoundError):
        storage.get_bytes(f"{prefix}nao-existe")


def test_exists(storage: S3Storage, prefix: str):
    assert storage.exists(f"{prefix}x") is False
    storage.put_object(f"{prefix}x", b"1")
    assert storage.exists(f"{prefix}x") is True


def test_delete_is_idempotent(storage: S3Storage, prefix: str):
    storage.put_object(f"{prefix}x", b"1")
    storage.delete_object(f"{prefix}x")
    storage.delete_object(f"{prefix}x")  # já não existe: não é erro
    assert storage.exists(f"{prefix}x") is False


def test_list_keys_only_returns_the_given_prefix(storage: S3Storage, prefix: str):
    storage.put_object(f"{prefix}a/1", b"1")
    storage.put_object(f"{prefix}a/2", b"2")
    storage.put_object(f"{prefix}b/1", b"3")
    assert sorted(storage.list_keys(f"{prefix}a/")) == [f"{prefix}a/1", f"{prefix}a/2"]
    assert storage.list_keys(f"{prefix}vazio/") == []


def test_delete_prefix_removes_only_that_prefix(storage: S3Storage, prefix: str):
    storage.put_object(f"{prefix}a/1", b"1")
    storage.put_object(f"{prefix}a/2", b"2")
    storage.put_object(f"{prefix}b/1", b"3")

    assert storage.delete_prefix(f"{prefix}a/") == 2

    assert storage.list_keys(prefix) == [f"{prefix}b/1"]


def test_upload_and_download_small_file(storage: S3Storage, prefix: str, tmp_path: Path):
    source = tmp_path / "origem.csv"
    source.write_text("a,b\n1,2\n", encoding="utf-8")

    storage.upload_file(source, f"{prefix}origem.csv", content_type="text/csv")
    target = tmp_path / "destino.csv"
    storage.download_file(f"{prefix}origem.csv", target)

    assert target.read_text(encoding="utf-8") == "a,b\n1,2\n"


def test_large_file_roundtrip_exercises_multipart(
    storage: S3Storage, prefix: str, tmp_path: Path
):
    """12 MB passam do limite de 8 MB do boto3, então o envio é feito em partes."""
    source = tmp_path / "grande.bin"
    source.write_bytes(os.urandom(12 * 1024 * 1024))

    storage.upload_file(source, f"{prefix}grande.bin")
    target = tmp_path / "volta.bin"
    storage.download_file(f"{prefix}grande.bin", target)

    assert hashlib.sha256(target.read_bytes()).hexdigest() == hashlib.sha256(
        source.read_bytes()
    ).hexdigest()


def test_download_missing_object_raises_not_found(
    storage: S3Storage, prefix: str, tmp_path: Path
):
    with pytest.raises(ObjectNotFoundError):
        storage.download_file(f"{prefix}nao-existe", tmp_path / "x")
