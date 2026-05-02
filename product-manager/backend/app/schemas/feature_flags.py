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


class FeatureFlagBase(BaseModel):
    key: str
    name: str
    description: str | None = None
    flag_type: str = "boolean"
    default_value: str = "false"
    is_enabled: bool = False
    rollout_percentage: int = 100
    tags: list[str] | None = None


class FeatureFlagCreate(FeatureFlagBase):
    project_id: UUID
    targeting_rules: list[dict[str, Any]] | None = None
    variations: list[dict[str, Any]] | None = None


class FeatureFlagUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    default_value: str | None = None
    is_enabled: bool | None = None
    is_archived: bool | None = None
    rollout_percentage: int | None = None
    targeting_rules: list[dict[str, Any]] | None = None
    variations: list[dict[str, Any]] | None = None
    tags: list[str] | None = None


class FeatureFlagRead(FeatureFlagBase):
    id: UUID
    project_id: UUID
    is_archived: bool
    targeting_rules: list[dict[str, Any]]
    variations: list[dict[str, Any]]
    tags: list[str]
    created_by: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("targeting_rules", "variations", "tags", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return [] if info.field_name in ["targeting_rules", "variations", "tags"] else {}
        return v or ([] if info.field_name in ["targeting_rules", "variations", "tags"] else {})


class FeatureFlagSegmentBase(BaseModel):
    name: str
    description: str | None = None
    rules: list[dict[str, Any]] | None = None
    is_active: bool = True
    match_type: str = "all"


class FeatureFlagSegmentCreate(FeatureFlagSegmentBase):
    project_id: UUID


class FeatureFlagSegmentRead(FeatureFlagSegmentBase):
    id: UUID
    project_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("rules", mode="before")
    @classmethod
    def parse_rules(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return []
        return v or []


class FeatureFlagEvaluationRequest(BaseModel):
    flag_key: str
    distinct_id: str
    properties: dict[str, Any] | None = None


class FeatureFlagEvaluationResult(BaseModel):
    flag_key: str
    value: str | bool
    is_enabled: bool
    reason: str
    variant: str | None = None
