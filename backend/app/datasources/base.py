from abc import ABC, abstractmethod
from typing import List, Optional
from app.models.datasource import (
    DataSourceConfig,
    QueryRequest,
    QueryResult,
    LogQueryResult
)


class BaseDataSource(ABC):
    """数据源抽象基类，定义所有数据源必须实现的接口"""
    
    def __init__(self, config: DataSourceConfig):
        self.config = config
        self.id = config.id
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """测试数据源连接"""
        pass
    
    @abstractmethod
    async def query(self, request: QueryRequest) -> QueryResult:
        """执行指标查询"""
        pass
    
    @abstractmethod
    async def query_logs(self, request: QueryRequest) -> LogQueryResult:
        """执行日志查询（如果支持）"""
        pass
    
    @abstractmethod
    async def get_metric_names(self) -> List[str]:
        """获取可用的指标名称列表"""
        pass
    
    @abstractmethod
    async def get_label_names(self, metric_name: Optional[str] = None) -> List[str]:
        """获取标签名称列表"""
        pass
    
    @abstractmethod
    async def get_label_values(self, label_name: str, metric_name: Optional[str] = None) -> List[str]:
        """获取指定标签的值列表"""
        pass
