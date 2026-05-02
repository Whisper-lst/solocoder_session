from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, field_validator
from pydantic_core.core_schema import ValidationInfo

try:
    import orjson

    def parse_json(value: str) -> Any:
        return orjson.loads(value)
except ImportError:
    import json

    def parse_json(value: str) -> Any:
        return json.loads(value)


class ProjectBase(BaseModel):
    name: str
    slug: str | None = None
    description: str | None = None
    icon_url: str | None = None
    is_public: bool = False


class ProjectCreate(ProjectBase):
    organization_id: UUID


class ProjectUpdate(BaseModel):
    name: str | None = None
    slug: str | None = None
    description: str | None = None
    icon_url: str | None = None
    is_public: bool | None = None
    config: dict[str, Any] | None = None


class ProjectRead(ProjectBase):
    id: UUID
    organization_id: UUID
    config: dict[str, Any]
    api_key: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("config", mode="before")
    @classmethod
    def parse_config(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}
