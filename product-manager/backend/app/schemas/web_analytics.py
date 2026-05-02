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


class PageViewBase(BaseModel):
    page_url: str
    page_title: str | None = None
    referrer: str | None = None
    user_agent: str | None = None
    ip_address: str | None = None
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
    language: str | None = None
    time_on_page: int = 0
    scroll_depth: int = 0
    utm_source: str | None = None
    utm_medium: str | None = None
    utm_campaign: str | None = None
    utm_term: str | None = None
    utm_content: str | None = None


class PageViewCreate(PageViewBase):
    project_id: UUID
    session_id: str
    user_id: str | None = None
    timestamp: datetime | None = None


class PageViewRead(PageViewBase):
    id: UUID
    project_id: UUID
    session_id: str
    user_id: str | None
    referrer_domain: str | None
    is_bounce: bool
    is_entry: bool
    is_exit: bool
    timestamp: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WebSessionBase(BaseModel):
    start_time: datetime
    end_time: datetime
    duration: int
    page_count: int
    event_count: int
    pages_visited: list[str] | None = None
    entry_page: str
    exit_page: str
    referrer: str | None = None
    device_type: str | None = None
    browser: str | None = None
    os: str | None = None
    country: str | None = None
    region: str | None = None
    utm_source: str | None = None
    utm_medium: str | None = None
    utm_campaign: str | None = None


class WebSessionCreate(WebSessionBase):
    project_id: UUID
    session_id: str
    user_id: str | None = None
    is_bounce: bool = False
    is_new_user: bool = False
    is_returning_user: bool = False


class WebSessionRead(WebSessionBase):
    id: UUID
    project_id: UUID
    session_id: str
    user_id: str | None
    referrer_domain: str | None
    is_bounce: bool
    is_new_user: bool
    is_returning_user: bool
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


class TrafficSourceStats(BaseModel):
    source: str
    sessions: int
    pageviews: int
    bounce_rate: float
    avg_session_duration: int


class PagePerformance(BaseModel):
    page_url: str
    pageviews: int
    unique_pageviews: int
    avg_time_on_page: int
    bounce_rate: float
    exit_rate: float


class DailyStats(BaseModel):
    date: str
    sessions: int
    users: int
    new_users: int
    pageviews: int
    avg_session_duration: int
    bounce_rate: float
