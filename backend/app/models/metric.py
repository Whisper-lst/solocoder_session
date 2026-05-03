from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float, Index
from app.core.database import Base

class MetricDefinition(Base):
    __tablename__ = "metric_definitions"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    type = Column(String(50), nullable=False)
    unit = Column(String(50), nullable=True)
    labels = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('ix_metric_definitions_name', 'name'),
    )
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "type": self.type,
            "unit": self.unit,
            "labels": self.labels,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

class MetricValue(Base):
    __tablename__ = "metric_values"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_id = Column(Integer, nullable=False, index=True)
    value = Column(Float, nullable=False)
    labels = Column(JSON, nullable=False, default=dict)
    timestamp = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('ix_metric_values_timestamp', 'timestamp'),
        Index('ix_metric_values_metric_id_timestamp', 'metric_id', 'timestamp'),
    )
    
    def to_dict(self):
        return {
            "id": self.id,
            "metric_id": self.metric_id,
            "value": self.value,
            "labels": self.labels,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
