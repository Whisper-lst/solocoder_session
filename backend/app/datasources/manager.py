from typing import Dict, Optional, List
from datetime import datetime
import json
import os

from app.models.datasource import DataSourceConfig
from app.datasources.factory import data_source_factory
from app.datasources.base import BaseDataSource


class DataSourceManager:
    """数据源管理器，负责管理已配置的数据源实例"""
    
    def __init__(self, config_file: str = "datasources.json"):
        self._config_file = config_file
        self._configs: Dict[str, DataSourceConfig] = {}
        self._instances: Dict[str, BaseDataSource] = {}
        self._default_id: Optional[str] = None
        
        self._load_configs()
    
    def _load_configs(self):
        if os.path.exists(self._config_file):
            try:
                with open(self._config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data.get("datasources", []):
                        config = DataSourceConfig(**item)
                        self._configs[config.id] = config
                        if config.is_default:
                            self._default_id = config.id
            except Exception:
                pass
    
    def _save_configs(self):
        data = {
            "datasources": [config.model_dump() for config in self._configs.values()]
        }
        with open(self._config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, default=str, indent=2)
    
    def add_data_source(self, config: DataSourceConfig) -> DataSourceConfig:
        if not config.id:
            config.id = f"ds_{int(datetime.now().timestamp())}"
        
        if config.is_default:
            for existing_config in self._configs.values():
                existing_config.is_default = False
            self._default_id = config.id
        
        self._configs[config.id] = config
        
        if config.id in self._instances:
            del self._instances[config.id]
        
        self._save_configs()
        return config
    
    def update_data_source(self, config_id: str, config: DataSourceConfig) -> Optional[DataSourceConfig]:
        if config_id not in self._configs:
            return None
        
        config.id = config_id
        
        if config.is_default:
            for existing_config in self._configs.values():
                if existing_config.id != config_id:
                    existing_config.is_default = False
            self._default_id = config_id
        
        self._configs[config_id] = config
        
        if config_id in self._instances:
            del self._instances[config_id]
        
        self._save_configs()
        return config
    
    def delete_data_source(self, config_id: str) -> bool:
        if config_id not in self._configs:
            return False
        
        del self._configs[config_id]
        
        if config_id in self._instances:
            del self._instances[config_id]
        
        if self._default_id == config_id:
            self._default_id = None
            if self._configs:
                first_id = next(iter(self._configs.keys()))
                self._configs[first_id].is_default = True
                self._default_id = first_id
        
        self._save_configs()
        return True
    
    def get_data_source(self, config_id: Optional[str] = None) -> Optional[BaseDataSource]:
        target_id = config_id or self._default_id
        
        if not target_id:
            return None
        
        if target_id in self._instances:
            return self._instances[target_id]
        
        config = self._configs.get(target_id)
        if not config:
            return None
        
        instance = data_source_factory.create(config)
        self._instances[target_id] = instance
        return instance
    
    def get_config(self, config_id: str) -> Optional[DataSourceConfig]:
        return self._configs.get(config_id)
    
    def get_all_configs(self) -> List[DataSourceConfig]:
        return list(self._configs.values())


data_source_manager = DataSourceManager()
