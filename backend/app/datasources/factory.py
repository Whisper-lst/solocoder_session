from typing import Dict, Type, Optional
from app.datasources.base import BaseDataSource
from app.datasources.prometheus import PrometheusDataSource
from app.models.datasource import DataSourceConfig, DataSourceType


class DataSourceFactory:
    """数据源工厂，根据类型创建对应的数据源实例"""
    
    _data_sources: Dict[DataSourceType, Type[BaseDataSource]] = {
        DataSourceType.PROMETHEUS: PrometheusDataSource,
    }
    
    @classmethod
    def register(cls, datasource_type: DataSourceType, datasource_class: Type[BaseDataSource]):
        cls._data_sources[datasource_type] = datasource_class
    
    @classmethod
    def create(cls, config: DataSourceConfig) -> BaseDataSource:
        datasource_class = cls._data_sources.get(config.type)
        
        if not datasource_class:
            raise ValueError(f"Unsupported datasource type: {config.type}")
        
        return datasource_class(config)
    
    @classmethod
    def get_supported_types(cls):
        return list(cls._data_sources.keys())


data_source_factory = DataSourceFactory()
