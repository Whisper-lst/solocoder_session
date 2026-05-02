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


class PipelineBase(BaseModel):
    name: str
    description: str | None = None
    pipeline_type: str = "event"
    status: str = "draft"
    version: int = 1
    config: dict[str, Any] | None = None
    source_config: dict[str, Any] | None = None
    transform_config: list[dict[str, Any]] | None = None
    destination_config: dict[str, Any] | None = None
    error_handling: dict[str, Any] | None = None
    retry_policy: dict[str, Any] | None = None
    schedule_type: str = "realtime"
    cron_expression: str | None = None
    is_active: bool = False


class PipelineCreate(PipelineBase):
    project_id: UUID


class PipelineUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    status: str | None = None
    config: dict[str, Any] | None = None
    source_config: dict[str, Any] | None = None
    transform_config: list[dict[str, Any]] | None = None
    destination_config: dict[str, Any] | None = None
    error_handling: dict[str, Any] | None = None
    retry_policy: dict[str, Any] | None = None
    schedule_type: str | None = None
    cron_expression: str | None = None
    is_active: bool | None = None


class PipelineRead(PipelineBase):
    id: UUID
    project_id: UUID
    last_run_at: datetime | None
    next_run_at: datetime | None
    created_by: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator(
        "config",
        "source_config",
        "transform_config",
        "destination_config",
        "error_handling",
        "retry_policy",
        mode="before",
    )
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return [] if info.field_name == "transform_config" else {}
        return v or ([] if info.field_name == "transform_config" else {})


class PipelineRunBase(BaseModel):
    run_id: str
    status: str = "pending"
    trigger_type: str
    start_time: datetime
    end_time: datetime | None = None
    duration_ms: int = 0
    records_processed: int = 0
    records_succeeded: int = 0
    records_failed: int = 0
    source_stats: dict[str, Any] | None = None
    transform_stats: dict[str, Any] | None = None
    destination_stats: dict[str, Any] | None = None
    error_message: str | None = None
    error_details: dict[str, Any] | None = None
    log_s3_key: str | None = None
    trigger_by: str | None = None


class PipelineRunCreate(PipelineRunBase):
    pipeline_id: UUID


class PipelineRunRead(PipelineRunBase):
    id: UUID
    pipeline_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator(
        "source_stats", "transform_stats", "destination_stats", "error_details", mode="before"
    )
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class PipelineSourceBase(BaseModel):
    name: str
    source_type: str
    description: str | None = None
    config: dict[str, Any] | None = None
    credentials: dict[str, Any] | None = None
    is_active: bool = True


class PipelineSourceCreate(PipelineSourceBase):
    project_id: UUID


class PipelineSourceRead(PipelineSourceBase):
    id: UUID
    project_id: UUID
    last_sync_at: datetime | None
    sync_status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("config", "credentials", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class PipelineDestinationBase(BaseModel):
    name: str
    destination_type: str
    description: str | None = None
    config: dict[str, Any] | None = None
    credentials: dict[str, Any] | None = None
    is_active: bool = True
    batch_size: int = 1000
    max_retries: int = 3


class PipelineDestinationCreate(PipelineDestinationBase):
    project_id: UUID


class PipelineDestinationRead(PipelineDestinationBase):
    id: UUID
    project_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("config", "credentials", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class PipelineTransformationBase(BaseModel):
    name: str
    description: str | None = None
    transformation_type: str = "script"
    script_language: str = "javascript"
    script_content: str = ""
    config: dict[str, Any] | None = None
    is_active: bool = True
    version: int = 1


class PipelineTransformationCreate(PipelineTransformationBase):
    project_id: UUID


class PipelineTransformationRead(PipelineTransformationBase):
    id: UUID
    project_id: UUID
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
