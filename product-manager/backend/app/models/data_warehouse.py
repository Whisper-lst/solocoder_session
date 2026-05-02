from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class ExternalDataSourceType(StrEnum):
    STRIPE = "stripe"
    HUBSPOT = "hubspot"
    ZENDESK = "zendesk"
    GOOGLE_ANALYTICS = "google_analytics"
    FACEBOOK_ADS = "facebook_ads"
    INTERCOM = "intercom"
    MIXPANEL = "mixpanel"
    AMPLITUDE = "amplitude"
    SEGMENT = "segment"
    CUSTOM = "custom"


class SyncStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"


class SyncScheduleType(StrEnum):
    MANUAL = "manual"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    CUSTOM = "custom"


class DataWarehouse(BaseModel):
    __tablename__ = "data_warehouses"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    warehouse_type: Mapped[str] = mapped_column(String(50), default="postgres")
    connection_string: Mapped[str | None] = mapped_column(Text, nullable=True)
    config: Mapped[str] = mapped_column(String, default="{}")
    credentials: Mapped[str] = mapped_column(String, default="{}")
    is_active: Mapped[bool] = mapped_column(default=True)
    is_default: Mapped[bool] = mapped_column(default=False)
    last_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sync_status: Mapped[str] = mapped_column(String(20), default="idle")


class ExternalDataSource(BaseModel):
    __tablename__ = "external_data_sources"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(
        Enum(ExternalDataSourceType), index=True
    )
    config: Mapped[str] = mapped_column(String, default="{}")
    credentials: Mapped[str] = mapped_column(String, default="{}")
    oauth_config: Mapped[str] = mapped_column(String, default="{}")
    is_connected: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    sync_schedule_type: Mapped[str] = mapped_column(
        String(20), default=SyncScheduleType.DAILY
    )
    sync_cron_expression: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sync_table_config: Mapped[str] = mapped_column(String, default="{}")
    last_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_sync_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    last_sync_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_by: Mapped[str] = mapped_column(String(36))


class SyncJob(BaseModel):
    __tablename__ = "sync_jobs"

    data_source_id: Mapped[UUID] = mapped_column(
        ForeignKey("external_data_sources.id", ondelete="CASCADE"),
        index=True,
    )
    job_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    status: Mapped[str] = mapped_column(
        Enum(SyncStatus), default=SyncStatus.PENDING, index=True
    )
    trigger_type: Mapped[str] = mapped_column(String(20))
    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    tables_synced: Mapped[str] = mapped_column(String, default="[]")
    total_records: Mapped[int] = mapped_column(Integer, default=0)
    new_records: Mapped[int] = mapped_column(Integer, default=0)
    updated_records: Mapped[int] = mapped_column(Integer, default=0)
    deleted_records: Mapped[int] = mapped_column(Integer, default=0)
    failed_records: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_details: Mapped[str] = mapped_column(String, default="{}")
    sync_config: Mapped[str] = mapped_column(String, default="{}")
    progress_percent: Mapped[int] = mapped_column(Integer, default=0)
    log_s3_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    triggered_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class SyncLog(BaseModel):
    __tablename__ = "sync_logs"

    sync_job_id: Mapped[UUID] = mapped_column(
        ForeignKey("sync_jobs.id", ondelete="CASCADE"),
        index=True,
    )
    log_level: Mapped[str] = mapped_column(String(20), default="info")
    message: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    table_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    record_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    details: Mapped[str] = mapped_column(String, default="{}")


class DataWarehouseTable(BaseModel):
    __tablename__ = "data_warehouse_tables"

    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("data_warehouses.id", ondelete="CASCADE"),
        index=True,
    )
    table_name: Mapped[str] = mapped_column(String(255), index=True)
    schema_name: Mapped[str] = mapped_column(String(255), default="public")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    columns: Mapped[str] = mapped_column(String, default="[]")
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    last_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(default=True)
    sync_config: Mapped[str] = mapped_column(String, default="{}")


class DataSourceSchema(BaseModel):
    __tablename__ = "data_source_schemas"

    data_source_id: Mapped[UUID] = mapped_column(
        ForeignKey("external_data_sources.id", ondelete="CASCADE"),
        index=True,
    )
    table_name: Mapped[str] = mapped_column(String(255), index=True)
    display_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    columns: Mapped[str] = mapped_column(String, default="[]")
    primary_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    foreign_keys: Mapped[str] = mapped_column(String, default="[]")
    sample_data: Mapped[str] = mapped_column(String, default="[]")
    is_enabled: Mapped[bool] = mapped_column(default=True)
    sync_config: Mapped[str] = mapped_column(String, default="{}")
    last_discovered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
