import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

DatasetName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class DatasetCreateIn(BaseModel):
    name: DatasetName


class DatasetUpdateIn(BaseModel):
    name: DatasetName


class DatasetOut(BaseModel):
    id: uuid.UUID
    name: str
    versions_count: int
    created_at: datetime
    updated_at: datetime


class ColumnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    name: str
    original_name: str
    inferred_type: str


class DatasetVersionOut(BaseModel):
    """Não expõe chaves de armazenamento: são detalhe interno do servidor."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_number: int
    status: str
    original_filename: str
    file_hash_sha256: str
    size_bytes: int
    row_count: int | None
    column_count: int | None
    error_code: str | None
    error_detail: str | None
    created_at: datetime
    processed_at: datetime | None


class DatasetVersionDetailOut(DatasetVersionOut):
    columns: list[ColumnOut]
