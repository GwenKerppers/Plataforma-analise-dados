import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base, TimestampMixin
from app.modules.datasets.domain import ColumnType, VersionStatus


def _one_of(column: str, values: type[VersionStatus] | type[ColumnType]) -> str:
    return f"{column} IN ({', '.join(repr(v.value) for v in values)})"


class Dataset(TimestampMixin, Base):
    """Identidade lógica de um conjunto de dados. Os dados em si ficam nas versões."""

    __tablename__ = "datasets"
    __table_args__ = (
        UniqueConstraint("owner_id", "name", name="uq_datasets_owner_id_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))


class DatasetVersion(TimestampMixin, Base):
    """Uma importação, imutável depois de pronta. Análises referenciam sempre uma versão."""

    __tablename__ = "dataset_versions"
    __table_args__ = (
        UniqueConstraint(
            "dataset_id", "version_number", name="uq_dataset_versions_dataset_id_version_number"
        ),
        CheckConstraint("version_number >= 1", name="version_number_positive"),
        CheckConstraint("size_bytes >= 0", name="size_bytes_non_negative"),
        CheckConstraint(_one_of("status", VersionStatus), name="status_valid"),
        # Uma versão só é READY com resultados completos: nada fica disponível pela metade.
        CheckConstraint(
            "status <> 'READY' OR (storage_key_parquet IS NOT NULL "
            "AND row_count IS NOT NULL AND column_count IS NOT NULL)",
            name="ready_has_results",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"))
    version_number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(
        String(24), default=VersionStatus.PENDING_CONFIRMATION.value
    )
    original_filename: Mapped[str] = mapped_column(String(255))  # só para exibição
    storage_key_original: Mapped[str] = mapped_column(String(512), unique=True)
    storage_key_parquet: Mapped[str | None] = mapped_column(String(512), unique=True)
    file_hash_sha256: Mapped[str] = mapped_column(String(64), index=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    row_count: Mapped[int | None] = mapped_column(BigInteger)
    column_count: Mapped[int | None] = mapped_column(Integer)
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_detail: Mapped[str | None] = mapped_column(String(500))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DatasetColumn(Base):
    """Uma coluna do esquema de uma versão. `name` é o nome normalizado (único na versão);
    `original_name` é o cabeçalho como veio no arquivo."""

    __tablename__ = "dataset_columns"
    __table_args__ = (
        UniqueConstraint("version_id", "position", name="uq_dataset_columns_version_id_position"),
        UniqueConstraint("version_id", "name", name="uq_dataset_columns_version_id_name"),
        CheckConstraint("position >= 0", name="position_non_negative"),
        CheckConstraint(_one_of("inferred_type", ColumnType), name="type_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_versions.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(255))
    original_name: Mapped[str] = mapped_column(String(255))
    inferred_type: Mapped[str] = mapped_column(String(16))
