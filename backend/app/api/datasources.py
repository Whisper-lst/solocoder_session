from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime

from app.models.datasource import (
    DataSourceConfig,
    DataSourceType,
    QueryRequest,
    QueryResult
)
from app.datasources.manager import data_source_manager
from app.datasources.factory import data_source_factory

router = APIRouter(prefix="/datasources", tags=["datasources"])


@router.get("/types", response_model=List[str])
async def get_supported_types():
    return [t.value for t in data_source_factory.get_supported_types()]


@router.get("/", response_model=List[DataSourceConfig])
async def list_datasources():
    return data_source_manager.get_all_configs()


@router.get("/{datasource_id}", response_model=DataSourceConfig)
async def get_datasource(datasource_id: str):
    config = data_source_manager.get_config(datasource_id)
    if not config:
        raise HTTPException(status_code=404, detail="DataSource not found")
    return config


@router.post("/", response_model=DataSourceConfig)
async def create_datasource(config: DataSourceConfig):
    return data_source_manager.add_data_source(config)


@router.put("/{datasource_id}", response_model=DataSourceConfig)
async def update_datasource(datasource_id: str, config: DataSourceConfig):
    updated = data_source_manager.update_data_source(datasource_id, config)
    if not updated:
        raise HTTPException(status_code=404, detail="DataSource not found")
    return updated


@router.delete("/{datasource_id}")
async def delete_datasource(datasource_id: str):
    deleted = data_source_manager.delete_data_source(datasource_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="DataSource not found")
    return {"message": "DataSource deleted"}


@router.post("/{datasource_id}/test")
async def test_datasource_connection(datasource_id: str):
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    connected = await ds.test_connection()
    return {"connected": connected}


@router.post("/query", response_model=QueryResult)
async def query_data(request: QueryRequest):
    ds = data_source_manager.get_data_source(request.datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.query(request)


@router.get("/{datasource_id}/metrics", response_model=List[str])
async def get_metric_names(datasource_id: str):
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.get_metric_names()


@router.get("/{datasource_id}/labels", response_model=List[str])
async def get_label_names(
    datasource_id: str,
    metric_name: Optional[str] = Query(None)
):
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.get_label_names(metric_name)


@router.get("/{datasource_id}/labels/{label_name}/values", response_model=List[str])
async def get_label_values(
    datasource_id: str,
    label_name: str,
    metric_name: Optional[str] = Query(None)
):
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.get_label_values(label_name, metric_name)
