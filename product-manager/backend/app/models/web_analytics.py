from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class PageView(BaseModel):
    __tablename__ = "page_views"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    user_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    page_url: Mapped[str] = mapped_column(String(2048), index=True)
    page_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    referrer: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    referrer_domain: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    user_agent: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    device_type: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    browser: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    browser_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    os: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    os_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    screen_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    screen_height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    viewport_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    viewport_height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    time_on_page: Mapped[int] = mapped_column(Integer, default=0)
    scroll_depth: Mapped[int] = mapped_column(Integer, default=0)
    is_bounce: Mapped[bool] = mapped_column(default=False)
    is_entry: Mapped[bool] = mapped_column(default=False)
    is_exit: Mapped[bool] = mapped_column(default=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    utm_source: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    utm_medium: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    utm_campaign: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    utm_term: Mapped[str | None] = mapped_column(String(255), nullable=True)
    utm_content: Mapped[str | None] = mapped_column(String(255), nullable=True)


class WebSession(BaseModel):
    __tablename__ = "web_sessions"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration: Mapped[int] = mapped_column(Integer, default=0)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    event_count: Mapped[int] = mapped_column(Integer, default=0)
    pages_visited: Mapped[str] = mapped_column(String, default="[]")
    entry_page: Mapped[str] = mapped_column(String(2048))
    exit_page: Mapped[str] = mapped_column(String(2048))
    referrer: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    referrer_domain: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    device_type: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    browser: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    os: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_bounce: Mapped[bool] = mapped_column(default=False)
    is_new_user: Mapped[bool] = mapped_column(default=False)
    is_returning_user: Mapped[bool] = mapped_column(default=False)
    utm_source: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    utm_medium: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    utm_campaign: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)


class CustomMetric(BaseModel):
    __tablename__ = "custom_metrics"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    key: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metric_type: Mapped[str] = mapped_column(String(20), default="count")
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    aggregation: Mapped[str] = mapped_column(String(20), default="sum")
    is_active: Mapped[bool] = mapped_column(default=True)
    tags: Mapped[str] = mapped_column(String, default="[]")


class CustomDimension(BaseModel):
    __tablename__ = "custom_dimensions"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    key: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    dimension_type: Mapped[str] = mapped_column(String(20), default="string")
    scope: Mapped[str] = mapped_column(String(20), default="user")
    is_active: Mapped[bool] = mapped_column(default=True)
    allowed_values: Mapped[str] = mapped_column(String, default="[]")
