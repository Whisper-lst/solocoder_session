from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

# 日志相关模型
class LogEntryBase(BaseModel):
    level: str = Field(default="info", description="日志级别")
    message: str = Field(..., description="日志消息")
    source: str = Field(..., description="日志来源")
    tags: Optional[List[str]] = Field(default=[], description="日志标签")
    metadata: Optional[Dict[str, Any]] = Field(default={}, description="附加元数据")

class LogEntryCreate(LogEntryBase):
    pass

class LogEntry(LogEntryBase):
    id: str = Field(..., description="日志ID")
    timestamp: datetime = Field(..., description="时间戳")
    
    class Config:
        from_attributes = True

class LogQuery(BaseModel):
    level: Optional[str] = Field(default=None, description="日志级别过滤")
    source: Optional[str] = Field(default=None, description="来源过滤")
    tags: Optional[List[str]] = Field(default=None, description="标签过滤")
    start_time: Optional[datetime] = Field(default=None, description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    search_text: Optional[str] = Field(default=None, description="搜索文本")
    limit: int = Field(default=100, ge=1, le=1000, description="返回数量限制")
    offset: int = Field(default=0, ge=0, description="偏移量")

# 指标相关模型
class MetricBase(BaseModel):
    name: str = Field(..., description="指标名称")
    value: float = Field(..., description="指标值")
    labels: Optional[Dict[str, str]] = Field(default={}, description="标签")
    unit: Optional[str] = Field(default=None, description="单位")

class MetricCreate(MetricBase):
    timestamp: Optional[datetime] = Field(default=None, description="时间戳")

class Metric(MetricBase):
    id: int = Field(..., description="指标ID")
    timestamp: datetime = Field(..., description="时间戳")
    
    class Config:
        from_attributes = True

class MetricQuery(BaseModel):
    name: Optional[str] = Field(default=None, description="指标名称")
    labels: Optional[Dict[str, str]] = Field(default=None, description="标签过滤")
    start_time: Optional[datetime] = Field(default=None, description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    aggregation: Optional[str] = Field(default=None, description="聚合方式")
    interval: Optional[str] = Field(default=None, description="时间间隔")

# 追踪相关模型
class SpanBase(BaseModel):
    trace_id: str = Field(..., description="追踪ID")
    span_id: str = Field(..., description="跨度ID")
    parent_span_id: Optional[str] = Field(default=None, description="父跨度ID")
    name: str = Field(..., description="跨度名称")
    kind: Optional[str] = Field(default="internal", description="跨度类型")
    start_time: datetime = Field(..., description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    attributes: Optional[Dict[str, Any]] = Field(default={}, description="属性")
    events: Optional[List[Dict[str, Any]]] = Field(default=[], description="事件")
    status: Optional[Dict[str, Any]] = Field(default={"code": 0, "description": "OK"}, description="状态")

class SpanCreate(SpanBase):
    pass

class Span(SpanBase):
    id: str = Field(..., description="跨度记录ID")
    duration: Optional[float] = Field(default=None, description="持续时间（微秒）")
    
    class Config:
        from_attributes = True

class TraceQuery(BaseModel):
    trace_id: Optional[str] = Field(default=None, description="追踪ID")
    service: Optional[str] = Field(default=None, description="服务名称")
    operation: Optional[str] = Field(default=None, description="操作名称")
    start_time: Optional[datetime] = Field(default=None, description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    min_duration: Optional[float] = Field(default=None, description="最小持续时间")
    max_duration: Optional[float] = Field(default=None, description="最大持续时间")
    status: Optional[str] = Field(default=None, description="状态过滤")
    limit: int = Field(default=100, ge=1, le=1000, description="返回数量限制")

# 仪表盘相关模型
class DashboardBase(BaseModel):
    name: str = Field(..., description="仪表盘名称")
    description: Optional[str] = Field(default=None, description="描述")
    layout: Optional[List[Any]] = Field(default=[], description="布局配置")
    widgets: Optional[List[Any]] = Field(default=[], description="组件列表")
    is_default: Optional[int] = Field(default=0, description="是否默认仪表盘")

class DashboardCreate(DashboardBase):
    pass

class DashboardUpdate(DashboardBase):
    pass

class Dashboard(DashboardBase):
    id: int = Field(..., description="仪表盘ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    
    class Config:
        from_attributes = True

# 警报相关模型
class AlertRuleBase(BaseModel):
    name: str = Field(..., description="警报规则名称")
    description: Optional[str] = Field(default=None, description="描述")
    query: str = Field(..., description="查询语句")
    condition: Dict[str, Any] = Field(..., description="触发条件")
    severity: Optional[str] = Field(default="warning", description="严重程度")
    enabled: Optional[bool] = Field(default=True, description="是否启用")
    notification_channels: Optional[List[Dict[str, Any]]] = Field(default=[], description="通知渠道")
    check_interval: Optional[int] = Field(default=60, description="检查间隔（秒）")

class AlertRuleCreate(AlertRuleBase):
    pass

class AlertRuleUpdate(AlertRuleBase):
    pass

class AlertRule(AlertRuleBase):
    id: int = Field(..., description="规则ID")
    last_check: Optional[datetime] = Field(default=None, description="上次检查时间")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    
    class Config:
        from_attributes = True

class AlertHistoryBase(BaseModel):
    rule_id: int = Field(..., description="规则ID")
    title: str = Field(..., description="标题")
    message: str = Field(..., description="消息")
    severity: Optional[str] = Field(default="warning", description="严重程度")
    status: Optional[str] = Field(default="firing", description="状态")
    labels: Optional[Dict[str, Any]] = Field(default={}, description="标签")
    annotations: Optional[Dict[str, Any]] = Field(default={}, description="注解")

class AlertHistoryCreate(AlertHistoryBase):
    pass

class AlertHistory(AlertHistoryBase):
    id: int = Field(..., description="记录ID")
    starts_at: datetime = Field(..., description="开始时间")
    ends_at: Optional[datetime] = Field(default=None, description="结束时间")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True

# 查询相关模型
class SQLQuery(BaseModel):
    query: str = Field(..., description="SQL 查询语句")
    parameters: Optional[Dict[str, Any]] = Field(default={}, description="查询参数")
    limit: Optional[int] = Field(default=1000, ge=1, le=10000, description="返回数量限制")
    timeout: Optional[int] = Field(default=30, ge=1, le=300, description="超时时间（秒）")

class QueryResult(BaseModel):
    columns: List[str] = Field(..., description="列名列表")
    rows: List[List[Any]] = Field(..., description="数据行")
    row_count: int = Field(..., description="总行数")
    execution_time: float = Field(..., description="执行时间（秒）")
