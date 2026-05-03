from datetime import datetime
from typing import List, Optional, Dict, Any, ClassVar
from pydantic import BaseModel, Field, field_serializer, model_serializer
from enum import Enum


class DataSourceType(str, Enum):
    PROMETHEUS = "prometheus"
    LOKI = "loki"
    ELASTICSEARCH = "elasticsearch"
    INFLUXDB = "influxdb"
    POSTGRES = "postgres"


class DataSourceConfig(BaseModel):
    SENSITIVE_FIELDS: ClassVar[List[str]] = [
        'basic_auth_password',
    ]
    MASK_VALUE: ClassVar[str] = '******'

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

    def model_dump_safe(self, mask_sensitive: bool = True) -> Dict[str, Any]:
        data = self.model_dump()
        if mask_sensitive:
            for field in self.SENSITIVE_FIELDS:
                if data.get(field) is not None:
                    data[field] = self.MASK_VALUE
        return data

    def model_dump_for_storage(self) -> Dict[str, Any]:
        return self.model_dump(exclude_none=True)

    @classmethod
    def model_validate_with_masked_password(
        cls,
        data: Dict[str, Any],
        existing_password: Optional[str] = None
    ) -> 'DataSourceConfig':
        if data.get('basic_auth_password') == cls.MASK_VALUE and existing_password:
            data = data.copy()
            data['basic_auth_password'] = existing_password
        return cls.model_validate(data)

    def is_valid(self) -> bool:
        if not self.name or not self.name.strip():
            return False
        if not self.url or not self.url.strip():
            return False
        if not self.type:
            return False
        if self.basic_auth:
            if not self.basic_auth_user or not self.basic_auth_user.strip():
                return False
        return True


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
