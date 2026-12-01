import uuid
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.datasets.models import Dataset, DatasetColumn, DatasetVersion

SortField = Literal["name", "created_at", "updated_at"]
SortOrder = Literal["asc", "desc"]


def _escape_like(text: str) -> str:
    """Faz `%` e `_` digitados pelo usuário valerem como caracteres comuns na busca."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class DatasetRepository:
    """Todo acesso a dataset exige o dono (`owner_id`): não existe busca só por id."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, dataset: Dataset) -> None:
        self.db.add(dataset)

    def delete(self, dataset: Dataset) -> None:
        self.db.delete(dataset)  # versões e colunas saem por ON DELETE CASCADE

    def get_owned(self, owner_id: uuid.UUID, dataset_id: uuid.UUID) -> Dataset | None:
        return self.db.scalar(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.owner_id == owner_id)
        )

    def count_versions(self, dataset_id: uuid.UUID) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(DatasetVersion)
                .where(DatasetVersion.dataset_id == dataset_id)
            )
            or 0
        )

    def count_versions_with_status(self, dataset_id: uuid.UUID, status: str) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(DatasetVersion)
                .where(DatasetVersion.dataset_id == dataset_id, DatasetVersion.status == status)
            )
            or 0
        )

    def list_owned(
        self,
        owner_id: uuid.UUID,
        *,
        query: str | None,
        sort: SortField,
        order: SortOrder,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[Dataset, int]], int]:
        filters = [Dataset.owner_id == owner_id]
        if query:
            filters.append(Dataset.name.ilike(f"%{_escape_like(query)}%", escape="\\"))

        total = (
            self.db.scalar(select(func.count()).select_from(Dataset).where(*filters)) or 0
        )

        counts = (
            select(DatasetVersion.dataset_id, func.count().label("versions_count"))
            .group_by(DatasetVersion.dataset_id)
            .subquery()
        )
        sort_column = {
            "name": Dataset.name,
            "created_at": Dataset.created_at,
            "updated_at": Dataset.updated_at,
        }[sort]
        ordering = sort_column.asc() if order == "asc" else sort_column.desc()

        rows = self.db.execute(
            select(Dataset, func.coalesce(counts.c.versions_count, 0))
            .outerjoin(counts, counts.c.dataset_id == Dataset.id)
            .where(*filters)
            .order_by(ordering, Dataset.id)  # desempate estável para a paginação
            .limit(limit)
            .offset(offset)
        ).all()
        return [(row[0], int(row[1])) for row in rows], total

    def list_versions(self, dataset_id: uuid.UUID) -> list[DatasetVersion]:
        return list(
            self.db.scalars(
                select(DatasetVersion)
                .where(DatasetVersion.dataset_id == dataset_id)
                .order_by(DatasetVersion.version_number.desc())
            )
        )

    def get_version(self, dataset_id: uuid.UUID, version_number: int) -> DatasetVersion | None:
        return self.db.scalar(
            select(DatasetVersion).where(
                DatasetVersion.dataset_id == dataset_id,
                DatasetVersion.version_number == version_number,
            )
        )

    def list_columns(self, version_id: uuid.UUID) -> list[DatasetColumn]:
        return list(
            self.db.scalars(
                select(DatasetColumn)
                .where(DatasetColumn.version_id == version_id)
                .order_by(DatasetColumn.position)
            )
        )
