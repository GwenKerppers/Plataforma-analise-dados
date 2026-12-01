import uuid
from enum import StrEnum


class VersionStatus(StrEnum):
    PENDING_CONFIRMATION = "PENDING_CONFIRMATION"  # arquivo recebido e prévia gerada
    PROCESSING = "PROCESSING"  # confirmada; conversão para Parquet em andamento
    READY = "READY"  # disponível para análise
    FAILED = "FAILED"  # o processamento falhou; nada fica disponível pela metade


class ColumnType(StrEnum):
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    STRING = "string"


def storage_prefix(dataset_id: uuid.UUID) -> str:
    """Prefixo de todos os objetos de um dataset no armazenamento. Gerado pelo sistema:
    nenhum nome vindo do usuário entra em chaves de armazenamento."""
    return f"datasets/{dataset_id}/"
