from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Resposta paginada padrão da API."""

    items: list[T]
    total: int
    page: int
    page_size: int
