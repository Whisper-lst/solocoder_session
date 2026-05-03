from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, DateTime, Float, Boolean, 
    Text, ForeignKey, Enum, Index, JSON
)
from sqlalchemy.orm import relationship, DeclarativeBase
import enum

class Base(DeclarativeBase):
    pass

class ServiceStatus(str, enum.Enum):
    UP = "up"
    DOWN = "down"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"

class AlertSeverity(str, enum.Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class AlertStatus(str, enum.Enum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"

class CheckType(str, enum.Enum):
    HTTP = "http"
    PING = "ping"
    TCP = "tcp"
    DNS = "dns"

class Service(Base):
    __tablename__ = "services"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    url = Column(String(500), nullable=True)
    status = Column(String(20), default=ServiceStatus.UP.value)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    metrics = relationship("Metric", back_populates="service", cascade="all, delete-orphan")
    logs = relationship("Log", back_populates="service", cascade="all, delete-orphan")
    traces = relationship("Trace", back_populates="service", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="service", cascade="all, delete-orphan")
    synthetic_checks = relationship("SyntheticCheck", back_populates="service", cascade="all, delete-orphan")

class Metric(Base):
    __tablename__ = "metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False, index=True)
    value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=True)
    labels = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    service = relationship("Service", back_populates="metrics")
    
    __table_args__ = (
        Index('ix_metrics_service_timestamp', 'service_id', 'timestamp'),
    )

class Log(Base):
    __tablename__ = "logs"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    level = Column(String(20), default="INFO", index=True)
    message = Column(Text, nullable=False)
    source = Column(String(100), nullable=True)
    metadata = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    service = relationship("Service", back_populates="logs")
    
    __table_args__ = (
        Index('ix_logs_service_timestamp', 'service_id', 'timestamp'),
    )

class Trace(Base):
    __tablename__ = "traces"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    trace_id = Column(String(100), nullable=False, index=True)
    span_id = Column(String(100), nullable=False, index=True)
    parent_span_id = Column(String(100), nullable=True, index=True)
    operation_name = Column(String(200), nullable=False)
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False)
    duration_ms = Column(Float, nullable=False)
    attributes = Column(JSON, default=dict)
    status = Column(String(20), default="OK")
    
    service = relationship("Service", back_populates="traces")
    
    __table_args__ = (
        Index('ix_traces_trace_id', 'trace_id'),
    )

class Dashboard(Base):
    __tablename__ = "dashboards"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    layout = Column(JSON, default=list)
    widgets = Column(JSON, default=list)
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Widget(Base):
    __tablename__ = "widgets"
    
    id = Column(Integer, primary_key=True, index=True)
    dashboard_id = Column(Integer, ForeignKey("dashboards.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # line, bar, gauge, status, text, etc.
    config = Column(JSON, default=dict)
    position = Column(JSON, default=dict)

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), default=AlertSeverity.WARNING.value, index=True)
    status = Column(String(20), default=AlertStatus.OPEN.value, index=True)
    labels = Column(JSON, default=dict)
    annotations = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    
    service = relationship("Service", back_populates="alerts")

class NotificationChannel(Base):
    __tablename__ = "notification_channels"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # email, slack, webhook, etc.
    config = Column(JSON, default=dict)
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class SyntheticCheck(Base):
    __tablename__ = "synthetic_checks"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False, index=True)  # http, ping, tcp, dns
    target = Column(String(500), nullable=False)
    interval_seconds = Column(Integer, default=60)
    timeout_seconds = Column(Integer, default=10)
    config = Column(JSON, default=dict)
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    service = relationship("Service", back_populates="synthetic_checks")
    results = relationship("SyntheticCheckResult", back_populates="check", cascade="all, delete-orphan")

class SyntheticCheckResult(Base):
    __tablename__ = "synthetic_check_results"
    
    id = Column(Integer, primary_key=True, index=True)
    check_id = Column(Integer, ForeignKey("synthetic_checks.id", ondelete="CASCADE"), nullable=False, index=True)
    is_success = Column(Boolean, nullable=False, index=True)
    response_time_ms = Column(Float, nullable=True)
    status_code = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    metadata = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    check = relationship("SyntheticCheck", back_populates="results")
    
    __table_args__ = (
        Index('ix_check_results_check_timestamp', 'check_id', 'timestamp'),
    )
