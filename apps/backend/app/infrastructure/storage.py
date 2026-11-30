"""Armazenamento de objetos por trás de uma interface (ADR-003).

O resto da aplicação só conhece `ObjectStorage`. Qual servidor S3 está do outro lado
(RustFS em desenvolvimento, Amazon S3 em produção...) é detalhe de configuração.
"""

import logging
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, BinaryIO, Protocol

import boto3
from boto3.exceptions import Boto3Error
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings

logger = logging.getLogger("app.storage")

_NOT_FOUND_CODES = {"404", "NoSuchKey", "NotFound", "NoSuchBucket"}


class StorageError(Exception):
    """Falha ao falar com o armazenamento (rede, credenciais, servidor...)."""


class ObjectNotFoundError(StorageError):
    """O objeto pedido não existe."""


class ObjectStorage(Protocol):
    def ensure_bucket(self) -> None: ...
    def ping(self) -> None: ...
    def put_object(
        self, key: str, data: bytes | BinaryIO, *, content_type: str | None = None
    ) -> None: ...
    def get_bytes(self, key: str) -> bytes: ...
    def upload_file(self, path: Path, key: str, *, content_type: str | None = None) -> None: ...
    def download_file(self, key: str, path: Path) -> None: ...
    def exists(self, key: str) -> bool: ...
    def list_keys(self, prefix: str) -> list[str]: ...
    def delete_object(self, key: str) -> None: ...
    def delete_prefix(self, prefix: str) -> int: ...


def _error_code(exc: ClientError) -> str:
    return str(exc.response.get("Error", {}).get("Code", ""))


class S3Storage:
    """Implementação sobre boto3. Funciona com qualquer servidor compatível com S3."""

    def __init__(self, client: Any, bucket: str) -> None:
        self._client = client
        self.bucket = bucket

    @classmethod
    def create(
        cls,
        *,
        endpoint_url: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str,
        connect_timeout: int = 5,
        read_timeout: int = 60,
        max_attempts: int = 3,
    ) -> "S3Storage":
        client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(
                signature_version="s3v4",
                # Servidores que não são a AWS normalmente exigem endereçamento por caminho.
                s3={"addressing_style": "path"},
                # Os padrões novos do boto3 enviam checksums extras que alguns servidores
                # S3 compatíveis ainda não aceitam; pedimos só quando o protocolo exige.
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                retries={"max_attempts": max_attempts, "mode": "standard"},
                connect_timeout=connect_timeout,
                read_timeout=read_timeout,
            ),
        )
        return cls(client, bucket)

    @classmethod
    def from_settings(cls, settings: Settings) -> "S3Storage":
        return cls.create(
            endpoint_url=settings.s3_endpoint_url,
            bucket=settings.s3_bucket,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            region=settings.s3_region,
        )

    # ---------- infraestrutura ----------

    def ping(self) -> None:
        """Confere que o servidor responde e que o bucket existe e está acessível."""
        try:
            self._client.head_bucket(Bucket=self.bucket)
        except (ClientError, BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"bucket '{self.bucket}' inacessível") from exc

    def ensure_bucket(self) -> None:
        """Cria o bucket se não existir. Pode ser chamado várias vezes."""
        try:
            self._client.head_bucket(Bucket=self.bucket)
            return
        except ClientError as exc:
            if _error_code(exc) not in _NOT_FOUND_CODES:
                raise StorageError(f"não foi possível acessar o bucket '{self.bucket}'") from exc
        except (BotoCoreError, Boto3Error) as exc:
            raise StorageError("armazenamento indisponível") from exc

        try:
            self._client.create_bucket(Bucket=self.bucket)
        except ClientError as exc:
            # Outro processo pode ter criado o bucket entre a checagem e a criação.
            if _error_code(exc) not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                raise StorageError(f"não foi possível criar o bucket '{self.bucket}'") from exc
        except (BotoCoreError, Boto3Error) as exc:
            raise StorageError("armazenamento indisponível") from exc

    # ---------- objetos ----------

    def put_object(
        self, key: str, data: bytes | BinaryIO, *, content_type: str | None = None
    ) -> None:
        extra = {"ContentType": content_type} if content_type else {}
        try:
            self._client.put_object(Bucket=self.bucket, Key=key, Body=data, **extra)
        except (ClientError, BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao gravar '{key}'") from exc

    def get_bytes(self, key: str) -> bytes:
        """Lê o objeto inteiro em memória. Só para objetos pequenos; use `download_file`."""
        try:
            return self._client.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        except ClientError as exc:
            if _error_code(exc) in _NOT_FOUND_CODES:
                raise ObjectNotFoundError(key) from exc
            raise StorageError(f"falha ao ler '{key}'") from exc
        except (BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao ler '{key}'") from exc

    def upload_file(self, path: Path, key: str, *, content_type: str | None = None) -> None:
        """Envia um arquivo local (em partes, se for grande)."""
        extra = {"ContentType": content_type} if content_type else None
        try:
            self._client.upload_file(str(path), self.bucket, key, ExtraArgs=extra)
        except (ClientError, BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao enviar '{key}'") from exc

    def download_file(self, key: str, path: Path) -> None:
        """Baixa o objeto para um arquivo local, sem carregá-lo inteiro na memória."""
        try:
            self._client.download_file(self.bucket, key, str(path))
        except ClientError as exc:
            if _error_code(exc) in _NOT_FOUND_CODES:
                raise ObjectNotFoundError(key) from exc
            raise StorageError(f"falha ao baixar '{key}'") from exc
        except (BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao baixar '{key}'") from exc

    def exists(self, key: str) -> bool:
        try:
            self._client.head_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError as exc:
            if _error_code(exc) in _NOT_FOUND_CODES:
                return False
            raise StorageError(f"falha ao consultar '{key}'") from exc
        except (BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao consultar '{key}'") from exc

    def list_keys(self, prefix: str) -> list[str]:
        keys: list[str] = []
        try:
            paginator = self._client.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
                keys.extend(item["Key"] for item in page.get("Contents", []))
        except (ClientError, BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao listar '{prefix}'") from exc
        return keys

    def delete_object(self, key: str) -> None:
        """Remove o objeto. Não é erro se ele já não existir."""
        try:
            self._client.delete_object(Bucket=self.bucket, Key=key)
        except (ClientError, BotoCoreError, Boto3Error) as exc:
            raise StorageError(f"falha ao remover '{key}'") from exc

    def delete_prefix(self, prefix: str) -> int:
        """Remove tudo sob o prefixo e devolve quantos objetos foram removidos."""
        keys = self.list_keys(prefix)
        for key in keys:  # um a um: evita a operação em lote, onde a compatibilidade varia
            self.delete_object(key)
        return len(keys)


def wait_until_ready(
    storage: ObjectStorage, *, timeout_seconds: float = 30.0, interval_seconds: float = 2.0
) -> None:
    """Tenta `ensure_bucket` até funcionar (o servidor S3 pode demorar a subir)."""
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            storage.ensure_bucket()
            return
        except StorageError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(interval_seconds)


@lru_cache
def get_storage() -> ObjectStorage:
    return S3Storage.from_settings(get_settings())
