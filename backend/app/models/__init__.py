from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class DataSourceType(str, Enum):
    PROMETHEUS = "prometheus"
    LOKI = "loki"
    ELASTICSEARCH = "elasticsearch"
    INFLUXDB = "influxdb"
    POSTGRES = "postgres"


class DataSourceConfig(BaseModel):
    id: Optional[str] = None
    name: str
    type: DataSourceType
    url: str
    access: str = "proxy"
    basic_auth: bool = False
    basic_auth_user: Optional[str] = None
    basic_auth_password: Optional[str] = None
    json_data: Dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False


class QueryRequest(BaseModel):
    datasource_id: str
    query: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    step: Optional[str] = None
    max_data_points: Optional[int] = None


class DataPoint(BaseModel):
    timestamp: datetime
    value: float


class TimeSeries(BaseModel):
    name: str
    labels: Dict[str, str] = Field(default_factory=dict)
    values: List[DataPoint]


class QueryResult(BaseModel):
    success: bool
    data: List[TimeSeries] = Field(default_factory=list)
    error: Optional[str] = None


class LogLine(BaseModel):
    timestamp: datetime
    message: str
    labels: Dict[str, str] = Field(default_factory=dict)


class LogQueryResult(BaseModel):
    success: bool
    logs: List[LogLine] = Field(default_factory=list)
    error: Optional[str] = None
