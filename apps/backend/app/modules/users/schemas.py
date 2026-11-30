import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    created_at: datetime


class UserUpdateIn(BaseModel):
    """Só o nome é editável. Campos extras (ex.: e-mail) são rejeitados."""

    model_config = ConfigDict(extra="forbid")

    full_name: FullName
