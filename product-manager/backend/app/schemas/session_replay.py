from datetime import datetime, timedelta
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


class SessionRecordingBase(BaseModel):
    session_id: str
    user_id: str | None = None
    user_distinct_id: str | None = None
    start_time: datetime
    end_time: datetime
    duration: int
    event_count: int
    page_count: int
    pages_visited: list[str] | None = None
    start_url: str
    entry_point: str | None = None
    exit_point: str | None = None
    user_agent: str | None = None
    device_type: str | None = None
    browser: str | None = None
    browser_version: str | None = None
    os: str | None = None
    os_version: str | None = None
    screen_width: int | None = None
    screen_height: int | None = None
    viewport_width: int | None = None
    viewport_height: int | None = None
    country: str | None = None
    region: str | None = None
    city: str | None = None
    ip_address: str | None = None
    is_bookmarked: bool = False
    is_ignored: bool = False
    notes: str | None = None


class SessionRecordingCreate(SessionRecordingBase):
    project_id: UUID


class SessionRecordingUpdate(BaseModel):
    is_bookmarked: bool | None = None
    is_ignored: bool | None = None
    notes: str | None = None


class SessionRecordingRead(SessionRecordingBase):
    id: UUID
    project_id: UUID
    processed: bool
    processing_error: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("pages_visited", mode="before")
    @classmethod
    def parse_pages_visited(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return []
        return v or []


class SessionEventBase(BaseModel):
    event_type: str
    timestamp: datetime
    time_since_start: int
    data: dict[str, Any] | None = None
    element_selector: str | None = None
    element_text: str | None = None
    url: str | None = None


class SessionEventCreate(SessionEventBase):
    recording_id: UUID


class SessionEventRead(SessionEventBase):
    id: UUID
    recording_id: UUID
    data: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("data", mode="before")
    @classmethod
    def parse_data(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class SessionSnapshotBase(BaseModel):
    type: str
    timestamp: datetime
    time_since_start: int
    data: str
    checksum: str | None = None


class SessionSnapshotCreate(SessionSnapshotBase):
    recording_id: UUID


class SessionSnapshotRead(SessionSnapshotBase):
    id: UUID
    recording_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SessionListFilters(BaseModel):
    project_id: UUID
    user_id: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    min_duration: int | None = None
    max_duration: int | None = None
    device_type: str | None = None
    browser: str | None = None
    os: str | None = None
    country: str | None = None
    is_bookmarked: bool | None = None
    is_ignored: bool | None = None
    processed: bool | None = None
    page_url: str | None = None
