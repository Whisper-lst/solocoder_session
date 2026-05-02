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


class DataWarehouseBase(BaseModel):
    name: str
    description: str | None = None
    warehouse_type: str = "postgres"
    config: dict[str, Any] | None = None
    is_active: bool = True
    is_default: bool = False


class DataWarehouseCreate(DataWarehouseBase):
    project_id: UUID
    connection_string: str | None = None
    credentials: dict[str, Any] | None = None


class DataWarehouseUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    warehouse_type: str | None = None
    connection_string: str | None = None
    config: dict[str, Any] | None = None
    credentials: dict[str, Any] | None = None
    is_active: bool | None = None
    is_default: bool | None = None


class DataWarehouseRead(DataWarehouseBase):
    id: UUID
    project_id: UUID
    last_sync_at: datetime | None
    sync_status: str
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


class ExternalDataSourceBase(BaseModel):
    name: str
    description: str | None = None
    source_type: str
    config: dict[str, Any] | None = None
    is_active: bool = True
    sync_schedule_type: str = "daily"
    sync_cron_expression: str | None = None
    sync_table_config: dict[str, Any] | None = None


class ExternalDataSourceCreate(ExternalDataSourceBase):
    project_id: UUID
    credentials: dict[str, Any] | None = None
    oauth_config: dict[str, Any] | None = None


class ExternalDataSourceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    config: dict[str, Any] | None = None
    credentials: dict[str, Any] | None = None
    oauth_config: dict[str, Any] | None = None
    is_connected: bool | None = None
    is_active: bool | None = None
    sync_schedule_type: str | None = None
    sync_cron_expression: str | None = None
    sync_table_config: dict[str, Any] | None = None


class ExternalDataSourceRead(ExternalDataSourceBase):
    id: UUID
    project_id: UUID
    is_connected: bool
    last_sync_at: datetime | None
    last_sync_status: str | None
    last_sync_error: str | None
    next_sync_at: datetime | None
    created_by: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("config", "sync_table_config", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class SyncJobBase(BaseModel):
    job_id: str
    status: str = "pending"
    trigger_type: str
    start_time: datetime | None = None
    end_time: datetime | None = None
    duration_ms: int = 0
    total_records: int = 0
    new_records: int = 0
    updated_records: int = 0
    deleted_records: int = 0
    failed_records: int = 0
    progress_percent: int = 0
    error_message: str | None = None
    tables_synced: list[str] | None = None


class SyncJobCreate(SyncJobBase):
    data_source_id: UUID
    sync_config: dict[str, Any] | None = None
    triggered_by: str | None = None


class SyncJobRead(SyncJobBase):
    id: UUID
    data_source_id: UUID
    error_details: dict[str, Any]
    sync_config: dict[str, Any]
    log_s3_key: str | None
    triggered_by: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator(
        "tables_synced", "error_details", "sync_config", mode="before"
    )
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return [] if info.field_name == "tables_synced" else {}
        return v or ([] if info.field_name == "tables_synced" else {})


class SyncLogBase(BaseModel):
    log_level: str = "info"
    message: str
    timestamp: datetime
    table_name: str | None = None
    record_id: str | None = None
    details: dict[str, Any] | None = None


class SyncLogCreate(SyncLogBase):
    sync_job_id: UUID


class SyncLogRead(SyncLogBase):
    id: UUID
    sync_job_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("details", mode="before")
    @classmethod
    def parse_details(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class DataWarehouseTableBase(BaseModel):
    table_name: str
    schema_name: str = "public"
    description: str | None = None
    source_type: str | None = None
    columns: list[dict[str, Any]] | None = None
    row_count: int = 0
    is_active: bool = True
    sync_config: dict[str, Any] | None = None


class DataWarehouseTableCreate(DataWarehouseTableBase):
    warehouse_id: UUID
    source_id: str | None = None


class DataWarehouseTableRead(DataWarehouseTableBase):
    id: UUID
    warehouse_id: UUID
    source_id: str | None
    last_updated_at: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("columns", "sync_config", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return [] if info.field_name == "columns" else {}
        return v or ([] if info.field_name == "columns" else {})


class DataSourceSchemaBase(BaseModel):
    table_name: str
    display_name: str
    description: str | None = None
    columns: list[dict[str, Any]] | None = None
    primary_key: str | None = None
    foreign_keys: list[dict[str, Any]] | None = None
    sample_data: list[dict[str, Any]] | None = None
    is_enabled: bool = True
    sync_config: dict[str, Any] | None = None


class DataSourceSchemaCreate(DataSourceSchemaBase):
    data_source_id: UUID


class DataSourceSchemaRead(DataSourceSchemaBase):
    id: UUID
    data_source_id: UUID
    last_discovered_at: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("columns", "foreign_keys", "sample_data", "sync_config", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return [] if info.field_name in ["columns", "foreign_keys", "sample_data"] else {}
        return v or ([] if info.field_name in ["columns", "foreign_keys", "sample_data"] else {})


class TestConnectionRequest(BaseModel):
    source_type: str
    credentials: dict[str, Any]
    config: dict[str, Any] | None = None


class TestConnectionResult(BaseModel):
    success: bool
    message: str
    available_tables: list[str] | None = None
    error_details: dict[str, Any] | None = None


class DiscoverSchemaRequest(BaseModel):
    data_source_id: UUID


class DiscoverSchemaResult(BaseModel):
    tables: list[DataSourceSchemaRead]
    error_message: str | None = None


class TriggerSyncRequest(BaseModel):
    data_source_id: UUID
    tables: list[str] | None = None
    full_sync: bool = False
    sync_config: dict[str, Any] | None = None


class TriggerSyncResult(BaseModel):
    job_id: str
    sync_job_id: UUID
    status: str
    message: str


class AvailableDataSource(BaseModel):
    type: str
    name: str
    description: str
    icon: str | None = None
    auth_type: str
    supported_features: list[str]
    required_credentials: list[str]
    optional_credentials: list[str]


AVAILABLE_DATA_SOURCES: list[AvailableDataSource] = [
    AvailableDataSource(
        type="stripe",
        name="Stripe",
        description="Sync payments, customers, subscriptions, invoices, and more from Stripe.",
        icon="credit-card",
        auth_type="api_key",
        supported_features=[
            "customers",
            "subscriptions",
            "invoices",
            "charges",
            "products",
            "events",
            "balance_transactions",
            "payouts",
        ],
        required_credentials=["api_key"],
        optional_credentials=["account_id"],
    ),
    AvailableDataSource(
        type="hubspot",
        name="HubSpot",
        description="Sync contacts, companies, deals, tickets, and more from HubSpot CRM.",
        icon="users",
        auth_type="oauth",
        supported_features=[
            "contacts",
            "companies",
            "deals",
            "tickets",
            "products",
            "line_items",
            "engagements",
            "owners",
        ],
        required_credentials=["access_token"],
        optional_credentials=["refresh_token", "expires_at"],
    ),
    AvailableDataSource(
        type="zendesk",
        name="Zendesk",
        description="Sync tickets, users, organizations, comments, and more from Zendesk Support.",
        icon="headphones",
        auth_type="api_token",
        supported_features=[
            "tickets",
            "users",
            "organizations",
            "ticket_metrics",
            "satisfaction_ratings",
            "groups",
            "brands",
        ],
        required_credentials=["subdomain", "email", "api_token"],
        optional_credentials=[],
    ),
    AvailableDataSource(
        type="google_analytics",
        name="Google Analytics",
        description="Sync website analytics data from Google Analytics 4.",
        icon="bar-chart",
        auth_type="oauth",
        supported_features=[
            "users",
            "sessions",
            "pageviews",
            "events",
            "conversions",
            "revenue",
        ],
        required_credentials=["access_token", "property_id"],
        optional_credentials=["refresh_token", "expires_at"],
    ),
    AvailableDataSource(
        type="facebook_ads",
        name="Facebook Ads",
        description="Sync ad campaign data from Facebook Ads Manager.",
        icon="megaphone",
        auth_type="oauth",
        supported_features=[
            "campaigns",
            "ad_sets",
            "ads",
            "insights",
            "creatives",
        ],
        required_credentials=["access_token", "ad_account_id"],
        optional_credentials=["refresh_token", "expires_at"],
    ),
    AvailableDataSource(
        type="intercom",
        name="Intercom",
        description="Sync contacts, conversations, companies, and more from Intercom.",
        icon="message-circle",
        auth_type="api_key",
        supported_features=[
            "contacts",
            "conversations",
            "companies",
            "tags",
            "segments",
        ],
        required_credentials=["access_token"],
        optional_credentials=[],
    ),
]
