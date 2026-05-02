from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SessionRecording(BaseModel):
    __tablename__ = "session_recordings"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    user_distinct_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration: Mapped[int] = mapped_column(Integer, default=0)
    event_count: Mapped[int] = mapped_column(Integer, default=0)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    pages_visited: Mapped[str] = mapped_column(String, default="[]")
    start_url: Mapped[str] = mapped_column(String(2048))
    entry_point: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    exit_point: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    device_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    browser: Mapped[str | None] = mapped_column(String(50), nullable=True)
    browser_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    os: Mapped[str | None] = mapped_column(String(50), nullable=True)
    os_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    screen_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    screen_height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    viewport_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    viewport_height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    is_bookmarked: Mapped[bool] = mapped_column(default=False)
    is_ignored: Mapped[bool] = mapped_column(default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed: Mapped[bool] = mapped_column(default=False, index=True)
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def duration_timedelta(self) -> timedelta:
        return timedelta(seconds=self.duration)


class SessionEvent(BaseModel):
    __tablename__ = "session_events"

    recording_id: Mapped[UUID] = mapped_column(
        ForeignKey("session_recordings.id", ondelete="CASCADE"),
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    time_since_start: Mapped[int] = mapped_column(Integer)
    data: Mapped[str] = mapped_column(String, default="{}")
    element_selector: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    element_text: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)


class SessionSnapshot(BaseModel):
    __tablename__ = "session_snapshots"

    recording_id: Mapped[UUID] = mapped_column(
        ForeignKey("session_recordings.id", ondelete="CASCADE"),
        index=True,
    )
    type: Mapped[str] = mapped_column(String(20))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    time_since_start: Mapped[int] = mapped_column(Integer)
    data: Mapped[str] = mapped_column(String)
    checksum: Mapped[str] = mapped_column(String(64), nullable=True)
