from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

class ServiceStatus(str, Enum):
    UP = "up"
    DOWN = "down"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"

class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class AlertStatus(str, Enum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"

class CheckType(str, Enum):
    HTTP = "http"
    PING = "ping"
    TCP = "tcp"
    DNS = "dns"

class ServiceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    url: Optional[str] = None
    tags: List[str] = Field(default_factory=list)

class ServiceCreate(ServiceBase):
    pass

class ServiceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    url: Optional[str] = None
    status: Optional[ServiceStatus] = None
    tags: Optional[List[str]] = None

class ServiceResponse(ServiceBase):
    id: int
    status: ServiceStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class MetricBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    value: float
    unit: Optional[str] = None
    labels: Dict[str, str] = Field(default_factory=dict)
    service_id: int

class MetricCreate(MetricBase):
    timestamp: Optional[datetime] = None

class MetricResponse(MetricBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True

class MetricQuery(BaseModel):
    service_id: Optional[int] = None
    metric_name: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    labels: Optional[Dict[str, str]] = None

class LogBase(BaseModel):
    service_id: int
    level: str = Field(default="INFO")
    message: str
    source: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class LogCreate(LogBase):
    timestamp: Optional[datetime] = None

class LogResponse(LogBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True

class LogQuery(BaseModel):
    service_id: Optional[int] = None
    level: Optional[str] = None
    search_term: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    limit: int = Field(default=100, ge=1, le=1000)

class TraceBase(BaseModel):
    service_id: int
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    operation_name: str
    start_time: datetime
    end_time: datetime
    duration_ms: float
    attributes: Dict[str, Any] = Field(default_factory=dict)
    status: str = Field(default="OK")

class TraceCreate(TraceBase):
    pass

class TraceResponse(TraceBase):
    id: int

    class Config:
        from_attributes = True

class TraceQuery(BaseModel):
    service_id: Optional[int] = None
    trace_id: Optional[str] = None
    operation_name: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    min_duration_ms: Optional[float] = None
    status: Optional[str] = None

class DashboardBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    layout: List[Any] = Field(default_factory=list)
    widgets: List[Any] = Field(default_factory=list)
    is_public: bool = False

class DashboardCreate(DashboardBase):
    pass

class DashboardUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    layout: Optional[List[Any]] = None
    widgets: Optional[List[Any]] = None
    is_public: Optional[bool] = None

class DashboardResponse(DashboardBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class AlertBase(BaseModel):
    service_id: int
    name: str
    message: str
    severity: AlertSeverity = AlertSeverity.WARNING
    labels: Dict[str, str] = Field(default_factory=dict)
    annotations: Dict[str, str] = Field(default_factory=dict)

class AlertCreate(AlertBase):
    pass

class AlertUpdate(BaseModel):
    status: Optional[AlertStatus] = None
    message: Optional[str] = None
    severity: Optional[AlertSeverity] = None

class AlertResponse(AlertBase):
    id: int
    status: AlertStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class AlertQuery(BaseModel):
    service_id: Optional[int] = None
    status: Optional[AlertStatus] = None
    severity: Optional[AlertSeverity] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

class NotificationChannelBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: str
    config: Dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True

class NotificationChannelCreate(NotificationChannelBase):
    pass

class NotificationChannelUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    is_enabled: Optional[bool] = None

class NotificationChannelResponse(NotificationChannelBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class SyntheticCheckBase(BaseModel):
    service_id: int
    name: str
    type: CheckType
    target: str
    interval_seconds: int = Field(default=60, ge=10)
    timeout_seconds: int = Field(default=10, ge=1)
    config: Dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True

class SyntheticCheckCreate(SyntheticCheckBase):
    pass

class SyntheticCheckUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[CheckType] = None
    target: Optional[str] = None
    interval_seconds: Optional[int] = Field(None, ge=10)
    timeout_seconds: Optional[int] = Field(None, ge=1)
    config: Optional[Dict[str, Any]] = None
    is_enabled: Optional[bool] = None

class SyntheticCheckResponse(SyntheticCheckBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class SyntheticCheckResultResponse(BaseModel):
    id: int
    check_id: int
    is_success: bool
    response_time_ms: Optional[float]
    status_code: Optional[int]
    error_message: Optional[str]
    metadata: Dict[str, Any]
    timestamp: datetime

    class Config:
        from_attributes = True

class CheckResultQuery(BaseModel):
    check_id: Optional[int] = None
    service_id: Optional[int] = None
    is_success: Optional[bool] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    limit: int = Field(default=100, ge=1, le=1000)

class StatsResponse(BaseModel):
    total_services: int
    services_up: int
    services_down: int
    services_degraded: int
    total_alerts: int
    active_alerts: int
    critical_alerts: int
    total_metrics: int
    total_logs: int
    total_traces: int
    synthetic_checks_enabled: int
    recent_check_success_rate: float

class ServiceHealth(BaseModel):
    service_id: int
    service_name: str
    status: ServiceStatus
    uptime_24h: float
    avg_response_time_ms: float
    last_check_time: Optional[datetime]
    active_alerts_count: int
