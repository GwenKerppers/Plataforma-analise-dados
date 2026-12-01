import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.core.pagination import Page
from app.infrastructure.storage import ObjectStorage, get_storage
from app.modules.authentication.dependencies import CurrentUser, DbDep
from app.modules.datasets.repositories import SortField, SortOrder
from app.modules.datasets.schemas import (
    ColumnOut,
    DatasetCreateIn,
    DatasetOut,
    DatasetUpdateIn,
    DatasetVersionDetailOut,
    DatasetVersionOut,
)
from app.modules.datasets.services import DatasetService, DatasetSummary

router = APIRouter(prefix="/datasets", tags=["datasets"])


def get_dataset_service(
    db: DbDep, storage: Annotated[ObjectStorage, Depends(get_storage)]
) -> DatasetService:
    return DatasetService(db, storage)


ServiceDep = Annotated[DatasetService, Depends(get_dataset_service)]


def _out(summary: DatasetSummary) -> DatasetOut:
    dataset = summary.dataset
    return DatasetOut(
        id=dataset.id,
        name=dataset.name,
        versions_count=summary.versions_count,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


@router.post("", response_model=DatasetOut, status_code=201)
def create_dataset(body: DatasetCreateIn, user: CurrentUser, service: ServiceDep) -> DatasetOut:
    return _out(service.create(user, name=body.name))


@router.get("", response_model=Page[DatasetOut])
def list_datasets(
    user: CurrentUser,
    service: ServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sort: SortField = "created_at",
    order: SortOrder = "desc",
) -> Page[DatasetOut]:
    summaries, total = service.list_datasets(
        user, page=page, page_size=page_size, query=q, sort=sort, order=order
    )
    return Page[DatasetOut](
        items=[_out(summary) for summary in summaries],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: uuid.UUID, user: CurrentUser, service: ServiceDep) -> DatasetOut:
    return _out(service.get(user, dataset_id))


@router.patch("/{dataset_id}", response_model=DatasetOut)
def rename_dataset(
    dataset_id: uuid.UUID, body: DatasetUpdateIn, user: CurrentUser, service: ServiceDep
) -> DatasetOut:
    return _out(service.rename(user, dataset_id, name=body.name))


@router.delete("/{dataset_id}", status_code=204)
def delete_dataset(dataset_id: uuid.UUID, user: CurrentUser, service: ServiceDep) -> Response:
    service.delete(user, dataset_id)
    return Response(status_code=204)


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionOut])
def list_versions(
    dataset_id: uuid.UUID, user: CurrentUser, service: ServiceDep
) -> list[DatasetVersionOut]:
    return [
        DatasetVersionOut.model_validate(version)
        for version in service.list_versions(user, dataset_id)
    ]


@router.get("/{dataset_id}/versions/{version_number}", response_model=DatasetVersionDetailOut)
def get_version(
    dataset_id: uuid.UUID, version_number: int, user: CurrentUser, service: ServiceDep
) -> DatasetVersionDetailOut:
    version, columns = service.get_version(user, dataset_id, version_number)
    base = DatasetVersionOut.model_validate(version)
    return DatasetVersionDetailOut(
        **base.model_dump(),
        columns=[ColumnOut.model_validate(column) for column in columns],
    )

