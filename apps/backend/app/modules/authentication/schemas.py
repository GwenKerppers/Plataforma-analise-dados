import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.modules.users.schemas import FullName


class RegisterIn(BaseModel):
    email: EmailStr
    # Só comprimento (orientação do NIST): sem regras artificiais de composição.
    password: str = Field(min_length=12, max_length=128)
    full_name: FullName


class LoginIn(BaseModel):
    email: EmailStr
    # Sem mínimo no login, para não revelar a política; o máximo evita abuso de CPU.
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class SessionOut(BaseModel):
    """Uma sessão ativa. O `id` é o identificador da família, nunca o token nem seu hash."""

    id: uuid.UUID
    user_agent: str | None
    last_active_at: datetime
    expires_at: datetime


class PasswordResetRequestIn(BaseModel):
    email: EmailStr


class PasswordResetConfirmIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=12, max_length=128)


class MessageOut(BaseModel):
    message: str
