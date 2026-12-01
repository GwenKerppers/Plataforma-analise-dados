import logging
import uuid
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, StorageUnavailableError
from app.infrastructure.storage import ObjectStorage, StorageError
from app.modules.datasets.domain import VersionStatus, storage_prefix
from app.modules.datasets.models import Dataset, DatasetColumn, DatasetVersion
from app.modules.datasets.repositories import DatasetRepository, SortField, SortOrder
from app.modules.users.models import User

logger = logging.getLogger("app.datasets")

NAME_TAKEN = "Você já tem um dataset com esse nome."


@dataclass(frozen=True)
class DatasetSummary:
    dataset: Dataset
    versions_count: int


class DatasetService:
    def __init__(self, db: Session, storage: ObjectStorage) -> None:
        self.db = db
        self.storage = storage
        self.repo = DatasetRepository(db)

    def _owned(self, owner: User, dataset_id: uuid.UUID) -> Dataset:
        # Dataset de outro usuário é tratado exatamente como inexistente.
        dataset = self.repo.get_owned(owner.id, dataset_id)
        if dataset is None:
            raise NotFoundError("Dataset não encontrado.")
        return dataset

    def create(self, owner: User, *, name: str) -> DatasetSummary:
        dataset = Dataset(owner_id=owner.id, name=name)
        self.repo.add(dataset)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(NAME_TAKEN) from exc
        self.db.refresh(dataset)
        logger.info("dataset criado", extra={"context": {"dataset_id": str(dataset.id)}})
        return DatasetSummary(dataset, 0)

    def list_datasets(
        self,
        owner: User,
        *,
        page: int,
        page_size: int,
        query: str | None,
        sort: SortField,
        order: SortOrder,
    ) -> tuple[list[DatasetSummary], int]:
        rows, total = self.repo.list_owned(
            owner.id,
            query=query,
            sort=sort,
            order=order,
            limit=page_size,
            offset=(page - 1) * page_size,
        )
        return [DatasetSummary(dataset, count) for dataset, count in rows], total

    def get(self, owner: User, dataset_id: uuid.UUID) -> DatasetSummary:
        dataset = self._owned(owner, dataset_id)
        return DatasetSummary(dataset, self.repo.count_versions(dataset.id))

    def rename(self, owner: User, dataset_id: uuid.UUID, *, name: str) -> DatasetSummary:
        dataset = self._owned(owner, dataset_id)
        dataset.name = name
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(NAME_TAKEN) from exc
        self.db.refresh(dataset)
        return DatasetSummary(dataset, self.repo.count_versions(dataset.id))

    def delete(self, owner: User, dataset_id: uuid.UUID) -> None:
        dataset = self._owned(owner, dataset_id)
        if self.repo.count_versions_with_status(dataset.id, VersionStatus.PROCESSING.value):
            raise ConflictError("Há um processamento em andamento neste dataset. Aguarde.")

        # Primeiro o armazenamento (a limpeza pode ser repetida); só depois o banco. Se o
        # armazenamento falhar, o dataset continua existindo e o usuário pode tentar de novo.
        try:
            self.storage.delete_prefix(storage_prefix(dataset.id))
        except StorageError as exc:
            logger.error("falha ao limpar o armazenamento", exc_info=True)
            raise StorageUnavailableError() from exc

        self.repo.delete(dataset)
        self.db.commit()
        logger.info("dataset excluído", extra={"context": {"dataset_id": str(dataset_id)}})

    def list_versions(self, owner: User, dataset_id: uuid.UUID) -> list[DatasetVersion]:
        dataset = self._owned(owner, dataset_id)
        return self.repo.list_versions(dataset.id)

    def get_version(
        self, owner: User, dataset_id: uuid.UUID, version_number: int
    ) -> tuple[DatasetVersion, list[DatasetColumn]]:
        dataset = self._owned(owner, dataset_id)
        version = self.repo.get_version(dataset.id, version_number)
        if version is None:
            raise NotFoundError("Versão não encontrada.")
        return version, self.repo.list_columns(version.id)
