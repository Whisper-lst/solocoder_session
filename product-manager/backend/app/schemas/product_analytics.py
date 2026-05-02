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


class EventBase(BaseModel):
    event_name: str
    event_type: str = "custom"
    properties: dict[str, Any] | None = None
    user_properties: dict[str, Any] | None = None
    timestamp: datetime | None = None


class EventCreate(EventBase):
    project_id: UUID
    session_id: str
    user_id: str | None = None
    url: str | None = None
    referrer: str | None = None
    user_agent: str | None = None
    ip_address: str | None = None
    screen_resolution: str | None = None
    device_type: str | None = None
    browser: str | None = None
    os: str | None = None
    country: str | None = None
    region: str | None = None
    city: str | None = None


class EventRead(EventBase):
    id: UUID
    project_id: UUID
    session_id: str
    user_id: str | None
    properties: dict[str, Any]
    user_properties: dict[str, Any]
    timestamp: datetime
    url: str | None
    referrer: str | None
    user_agent: str | None
    ip_address: str | None
    screen_resolution: str | None
    device_type: str | None
    browser: str | None
    os: str | None
    country: str | None
    region: str | None
    city: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("properties", "user_properties", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class TimeSeriesData(BaseModel):
    timestamp: str
    value: float


class FunnelStep(BaseModel):
    step: int
    event_name: str
    count: int
    conversion_rate_from_start: float
    conversion_rate_from_previous: float


class FunnelAnalysisResult(BaseModel):
    project_id: UUID
    steps: list[FunnelStep]
    start_date: datetime
    end_date: datetime


class RetentionCohort(BaseModel):
    cohort: str
    cohort_size: int
    retention_rates: list[float]


class RetentionAnalysisResult(BaseModel):
    project_id: UUID
    start_event: str
    return_event: str
    start_date: datetime
    end_date: datetime
    retention_matrix: list[RetentionCohort]
