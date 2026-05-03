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


@router.get("/", response_model=List[dict])
async def list_datasources():
    configs = data_source_manager.get_all_configs()
    return [config.model_dump_safe(mask_sensitive=True) for config in configs]


@router.get("/{datasource_id}", response_model=dict)
async def get_datasource(datasource_id: str):
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    config = data_source_manager.get_config(datasource_id)
    if not config:
        raise HTTPException(status_code=404, detail="DataSource not found")
    return config.model_dump_safe(mask_sensitive=True)


@router.post("/", response_model=dict)
async def create_datasource(config: DataSourceConfig):
    if not config.is_valid():
        raise HTTPException(status_code=400, detail="Invalid datasource configuration")
    
    new_config = data_source_manager.add_data_source(config)
    if not new_config:
        raise HTTPException(status_code=400, detail="Failed to create datasource")
    return new_config.model_dump_safe(mask_sensitive=True)


@router.put("/{datasource_id}", response_model=dict)
async def update_datasource(datasource_id: str, config: DataSourceConfig):
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    if not config.is_valid():
        raise HTTPException(status_code=400, detail="Invalid datasource configuration")
    
    updated = data_source_manager.update_data_source(datasource_id, config)
    if not updated:
        raise HTTPException(status_code=404, detail="DataSource not found")
    return updated.model_dump_safe(mask_sensitive=True)


@router.delete("/{datasource_id}")
async def delete_datasource(datasource_id: str):
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    deleted = data_source_manager.delete_data_source(datasource_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="DataSource not found")
    return {"message": "DataSource deleted"}


@router.post("/{datasource_id}/test")
async def test_datasource_connection(datasource_id: str):
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    connected = await ds.test_connection()
    return {"connected": connected}


@router.post("/test")
async def test_datasource_connection_with_config(config: DataSourceConfig):
    if not config.is_valid():
        raise HTTPException(
            status_code=400, 
            detail="Invalid datasource configuration. Please check required fields: name, url, type."
        )
    
    connected = await data_source_manager.test_connection_with_config(config)
    return {"connected": connected}


@router.post("/query", response_model=QueryResult)
async def query_data(request: QueryRequest):
    if not request.datasource_id or not request.datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    ds = data_source_manager.get_data_source(request.datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.query(request)


@router.get("/{datasource_id}/metrics", response_model=List[str])
async def get_metric_names(datasource_id: str):
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.get_metric_names()


@router.get("/{datasource_id}/labels", response_model=List[str])
async def get_label_names(
    datasource_id: str,
    metric_name: Optional[str] = Query(None)
):
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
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
    if not datasource_id or not datasource_id.strip():
        raise HTTPException(status_code=400, detail="Invalid datasource ID")
    
    if not label_name or not label_name.strip():
        raise HTTPException(status_code=400, detail="Invalid label name")
    
    ds = data_source_manager.get_data_source(datasource_id)
    if not ds:
        raise HTTPException(status_code=404, detail="DataSource not found")
    
    return await ds.get_label_values(label_name, metric_name)
