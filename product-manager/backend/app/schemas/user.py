from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, StringConstraints


class UserBase(BaseModel):
    email: EmailStr
    full_name: Annotated[str, StringConstraints(min_length=1, max_length=255)]


class UserCreate(UserBase):
    password: Annotated[str, StringConstraints(min_length=8)]


class UserUpdate(BaseModel):
    full_name: str | None = None
    avatar_url: str | None = None


class UserRead(UserBase):
    id: UUID
    is_active: bool
    is_verified: bool
    role: str
    avatar_url: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenPayload(BaseModel):
    sub: str | None = None
