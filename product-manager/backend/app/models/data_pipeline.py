from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Pipeline(BaseModel):
    __tablename__ = "pipelines"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    pipeline_type: Mapped[str] = mapped_column(String(20), default="event")
    status: Mapped[str] = mapped_column(String(20), default="draft")
    version: Mapped[int] = mapped_column(Integer, default=1)
    config: Mapped[str] = mapped_column(String, default="{}")
    source_config: Mapped[str] = mapped_column(String, default="{}")
    transform_config: Mapped[str] = mapped_column(String, default="[]")
    destination_config: Mapped[str] = mapped_column(String, default="{}")
    error_handling: Mapped[str] = mapped_column(String, default="{}")
    retry_policy: Mapped[str] = mapped_column(String, default="{}")
    schedule_type: Mapped[str] = mapped_column(String(20), default="realtime")
    cron_expression: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String(36))


class PipelineRun(BaseModel):
    __tablename__ = "pipeline_runs"

    pipeline_id: Mapped[UUID] = mapped_column(
        ForeignKey("pipelines.id", ondelete="CASCADE"),
        index=True,
    )
    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    trigger_type: Mapped[str] = mapped_column(String(20))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    records_processed: Mapped[int] = mapped_column(Integer, default=0)
    records_succeeded: Mapped[int] = mapped_column(Integer, default=0)
    records_failed: Mapped[int] = mapped_column(Integer, default=0)
    source_stats: Mapped[str] = mapped_column(String, default="{}")
    transform_stats: Mapped[str] = mapped_column(String, default="{}")
    destination_stats: Mapped[str] = mapped_column(String, default="{}")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_details: Mapped[str] = mapped_column(String, default="{}")
    log_s3_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    trigger_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class PipelineSource(BaseModel):
    __tablename__ = "pipeline_sources"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    source_type: Mapped[str] = mapped_column(String(50), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    config: Mapped[str] = mapped_column(String, default="{}")
    credentials: Mapped[str] = mapped_column(String, default="{}")
    is_active: Mapped[bool] = mapped_column(default=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sync_status: Mapped[str] = mapped_column(String(20), default="idle")


class PipelineDestination(BaseModel):
    __tablename__ = "pipeline_destinations"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    destination_type: Mapped[str] = mapped_column(String(50), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    config: Mapped[str] = mapped_column(String, default="{}")
    credentials: Mapped[str] = mapped_column(String, default="{}")
    is_active: Mapped[bool] = mapped_column(default=True)
    batch_size: Mapped[int] = mapped_column(Integer, default=1000)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)


class PipelineTransformation(BaseModel):
    __tablename__ = "pipeline_transformations"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    transformation_type: Mapped[str] = mapped_column(String(20), default="script")
    script_language: Mapped[str] = mapped_column(String(20), default="javascript")
    script_content: Mapped[str] = mapped_column(Text, default="")
    config: Mapped[str] = mapped_column(String, default="{}")
    is_active: Mapped[bool] = mapped_column(default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
