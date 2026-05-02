"""数据仓库 API 端点"""

from datetime import datetime
from typing import Annotated, Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.data_warehouse import (
    DataWarehouse,
    ExternalDataSource,
    SyncJob,
    SyncLog,
    DataWarehouseTable,
    DataSourceSchema,
    SyncStatus,
    SyncScheduleType,
)
from app.schemas.data_warehouse import (
    DataWarehouseCreate,
    DataWarehouseRead,
    DataWarehouseUpdate,
    ExternalDataSourceCreate,
    ExternalDataSourceRead,
    ExternalDataSourceUpdate,
    SyncJobCreate,
    SyncJobRead,
    SyncLogCreate,
    SyncLogRead,
    DataWarehouseTableCreate,
    DataWarehouseTableRead,
    DataSourceSchemaCreate,
    DataSourceSchemaRead,
    TestConnectionRequest,
    TestConnectionResult,
    TriggerSyncRequest,
    TriggerSyncResult,
    DiscoverSchemaRequest,
    DiscoverSchemaResult,
    AVAILABLE_DATA_SOURCES,
    AvailableDataSource,
)
from app.services.sync_service import SyncService
from app.services.connectors.factory import connector_factory

router = APIRouter()


# ==================== 数据仓库管理 ====================


@router.post("/warehouses", response_model=DataWarehouseRead, status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    warehouse_data: DataWarehouseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """创建数据仓库"""
    import json

    if warehouse_data.is_default:
        existing_default = await db.execute(
            select(DataWarehouse).where(
                DataWarehouse.project_id == warehouse_data.project_id,
                DataWarehouse.is_default == True,
            )
        )
        if existing_default.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Default warehouse already exists for this project",
            )

    warehouse = DataWarehouse(
        project_id=warehouse_data.project_id,
        name=warehouse_data.name,
        description=warehouse_data.description,
        warehouse_type=warehouse_data.warehouse_type,
        connection_string=warehouse_data.connection_string,
        config=warehouse_data.config.model_dump_json() if warehouse_data.config else "{}",
        credentials=(
            warehouse_data.credentials.model_dump_json()
            if warehouse_data.credentials
            else "{}"
        ),
        is_active=warehouse_data.is_active,
        is_default=warehouse_data.is_default,
    )

    db.add(warehouse)
    await db.commit()
    await db.refresh(warehouse)

    return DataWarehouseRead.model_validate(warehouse)


@router.get("/warehouses", response_model=list[DataWarehouseRead])
async def list_warehouses(
    project_id: str,
    is_active: Optional[bool] = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """列出项目的数据仓库"""
    query = select(DataWarehouse).where(DataWarehouse.project_id == project_id)
    if is_active is not None:
        query = query.where(DataWarehouse.is_active == is_active)

    result = await db.execute(query)
    warehouses = result.scalars().all()

    return [DataWarehouseRead.model_validate(w) for w in warehouses]


@router.get("/warehouses/{warehouse_id}", response_model=DataWarehouseRead)
async def get_warehouse(
    warehouse_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """获取数据仓库详情"""
    result = await db.execute(
        select(DataWarehouse).where(DataWarehouse.id == warehouse_id)
    )
    warehouse = result.scalar_one_or_none()

    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    return DataWarehouseRead.model_validate(warehouse)


@router.patch("/warehouses/{warehouse_id}", response_model=DataWarehouseRead)
async def update_warehouse(
    warehouse_id: str,
    update_data: DataWarehouseUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """更新数据仓库"""
    import json

    result = await db.execute(
        select(DataWarehouse).where(DataWarehouse.id == warehouse_id)
    )
    warehouse = result.scalar_one_or_none()

    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)

    for key, value in update_dict.items():
        if value is not None:
            if key in ["config", "credentials"]:
                setattr(warehouse, key, json.dumps(value))
            else:
                setattr(warehouse, key, value)

    await db.commit()
    await db.refresh(warehouse)

    return DataWarehouseRead.model_validate(warehouse)


@router.delete("/warehouses/{warehouse_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_warehouse(
    warehouse_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """删除数据仓库"""
    result = await db.execute(
        select(DataWarehouse).where(DataWarehouse.id == warehouse_id)
    )
    warehouse = result.scalar_one_or_none()

    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    await db.delete(warehouse)
    await db.commit()


# ==================== 数据源管理 ====================


@router.get("/data-sources/available", response_model=list[AvailableDataSource])
async def get_available_data_sources() -> Any:
    """获取可用的数据源类型"""
    return AVAILABLE_DATA_SOURCES


@router.post("/data-sources/test-connection", response_model=TestConnectionResult)
async def test_data_source_connection(
    request: TestConnectionRequest,
) -> Any:
    """测试数据源连接"""
    if not connector_factory.is_supported(request.source_type):
        return TestConnectionResult(
            success=False,
            message=f"Unsupported data source type: {request.source_type}",
            error_details={
                "supported_types": connector_factory.get_supported_source_types()
            },
        )

    try:
        sync_service = SyncService(db=None)
        result = await sync_service.test_connection(
            source_type=request.source_type,
            credentials=request.credentials.model_dump() if request.credentials else {},
            config=request.config.model_dump() if request.config else None,
        )

        return TestConnectionResult(
            success=result.get("success", False),
            message=result.get("message", ""),
            available_tables=result.get("available_tables"),
        )

    except Exception as e:
        return TestConnectionResult(
            success=False,
            message=str(e),
            error_details={"error_type": type(e).__name__},
        )


@router.post("/data-sources", response_model=ExternalDataSourceRead, status_code=status.HTTP_201_CREATED)
async def create_data_source(
    source_data: ExternalDataSourceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """创建外部数据源"""
    import json

    if not connector_factory.is_supported(source_data.source_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported data source type: {source_data.source_type}",
        )

    data_source = ExternalDataSource(
        project_id=source_data.project_id,
        name=source_data.name,
        description=source_data.description,
        source_type=source_data.source_type,
        config=source_data.config.model_dump_json() if source_data.config else "{}",
        credentials=(
            source_data.credentials.model_dump_json()
            if source_data.credentials
            else "{}"
        ),
        oauth_config=(
            source_data.oauth_config.model_dump_json()
            if source_data.oauth_config
            else "{}"
        ),
        is_connected=False,
        is_active=source_data.is_active,
        sync_schedule_type=source_data.sync_schedule_type,
        sync_cron_expression=source_data.sync_cron_expression,
        sync_table_config=(
            source_data.sync_table_config.model_dump_json()
            if source_data.sync_table_config
            else "{}"
        ),
        created_by="system",
    )

    db.add(data_source)
    await db.commit()
    await db.refresh(data_source)

    return ExternalDataSourceRead.model_validate(data_source)


@router.get("/data-sources", response_model=list[ExternalDataSourceRead])
async def list_data_sources(
    project_id: str,
    source_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """列出项目的外部数据源"""
    query = select(ExternalDataSource).where(
        ExternalDataSource.project_id == project_id
    )

    if source_type:
        query = query.where(ExternalDataSource.source_type == source_type)
    if is_active is not None:
        query = query.where(ExternalDataSource.is_active == is_active)

    result = await db.execute(query)
    sources = result.scalars().all()

    return [ExternalDataSourceRead.model_validate(s) for s in sources]


@router.get("/data-sources/{source_id}", response_model=ExternalDataSourceRead)
async def get_data_source(
    source_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """获取外部数据源详情"""
    result = await db.execute(
        select(ExternalDataSource).where(ExternalDataSource.id == source_id)
    )
    data_source = result.scalar_one_or_none()

    if not data_source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found",
        )

    return ExternalDataSourceRead.model_validate(data_source)


@router.patch("/data-sources/{source_id}", response_model=ExternalDataSourceRead)
async def update_data_source(
    source_id: str,
    update_data: ExternalDataSourceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """更新外部数据源"""
    import json

    result = await db.execute(
        select(ExternalDataSource).where(ExternalDataSource.id == source_id)
    )
    data_source = result.scalar_one_or_none()

    if not data_source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)

    for key, value in update_dict.items():
        if value is not None:
            if key in ["config", "credentials", "oauth_config", "sync_table_config"]:
                setattr(data_source, key, json.dumps(value))
            else:
                setattr(data_source, key, value)

    await db.commit()
    await db.refresh(data_source)

    return ExternalDataSourceRead.model_validate(data_source)


@router.delete("/data-sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_data_source(
    source_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """删除外部数据源"""
    result = await db.execute(
        select(ExternalDataSource).where(ExternalDataSource.id == source_id)
    )
    data_source = result.scalar_one_or_none()

    if not data_source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found",
        )

    await db.delete(data_source)
    await db.commit()


# ==================== Schema 发现 ====================


@router.post("/data-sources/{source_id}/discover-schema")
async def discover_schema(
    source_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """发现数据源的 schema"""
    sync_service = SyncService(db=db)

    try:
        result = await sync_service.discover_schema(data_source_id=source_id)

        return DiscoverSchemaResult(
            tables=result.get("tables", []),
            error_message=result.get("error_message"),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


# ==================== 同步管理 ====================


@router.post("/sync", response_model=TriggerSyncResult, status_code=status.HTTP_202_ACCEPTED)
async def trigger_sync(
    request: TriggerSyncRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """触发同步任务"""
    sync_service = SyncService(db=db)

    try:
        result = await sync_service.trigger_sync(
            data_source_id=str(request.data_source_id),
            tables=request.tables,
            full_sync=request.full_sync,
            sync_config=(
                request.sync_config.model_dump() if request.sync_config else None
            ),
        )

        return TriggerSyncResult(
            job_id=result["job_id"],
            sync_job_id=result["sync_job_id"],
            status=result["status"],
            message=result["message"],
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/sync-jobs/{job_id}", response_model=SyncJobRead)
async def get_sync_job_status(
    job_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """获取同步任务状态"""
    sync_service = SyncService(db=db)

    result = await sync_service.get_sync_job_status(job_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sync job not found",
        )

    result_obj = SyncJob(**result)
    return SyncJobRead.model_validate(result_obj)


@router.post("/sync-jobs/{job_id}/cancel", response_model=dict)
async def cancel_sync_job(
    job_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """取消同步任务"""
    sync_service = SyncService(db=db)

    cancelled = await sync_service.cancel_sync_job(job_id)
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel this sync job",
        )

    return {"message": "Sync job cancelled successfully"}


@router.get("/data-sources/{source_id}/sync-history", response_model=list[SyncJobRead])
async def get_sync_history(
    source_id: str,
    limit: int = Query(50, ge=1, le=500),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """获取同步历史"""
    sync_service = SyncService(db=db)

    history = await sync_service.get_sync_history(
        data_source_id=source_id, limit=limit
    )

    return history


# ==================== 同步日志 ====================


@router.get("/sync-jobs/{job_id}/logs", response_model=list[SyncLogRead])
async def get_sync_logs(
    job_id: str,
    log_level: Optional[str] = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """获取同步任务日志"""
    query = select(SyncLog).where(SyncLog.sync_job_id == job_id)

    if log_level:
        query = query.where(SyncLog.log_level == log_level)

    query = query.order_by(SyncLog.timestamp)

    result = await db.execute(query)
    logs = result.scalars().all()

    return [SyncLogRead.model_validate(l) for l in logs]


# ==================== 数据仓库表管理 ====================


@router.post("/warehouses/{warehouse_id}/tables", response_model=DataWarehouseTableRead, status_code=status.HTTP_201_CREATED)
async def create_warehouse_table(
    warehouse_id: str,
    table_data: DataWarehouseTableCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """创建数据仓库表"""
    import json

    table = DataWarehouseTable(
        warehouse_id=table_data.warehouse_id,
        table_name=table_data.table_name,
        schema_name=table_data.schema_name,
        description=table_data.description,
        source_type=table_data.source_type,
        source_id=table_data.source_id,
        columns=table_data.columns.model_dump_json() if table_data.columns else "[]",
        row_count=table_data.row_count,
        is_active=table_data.is_active,
        sync_config=(
            table_data.sync_config.model_dump_json() if table_data.sync_config else "{}"
        ),
    )

    db.add(table)
    await db.commit()
    await db.refresh(table)

    return DataWarehouseTableRead.model_validate(table)


@router.get("/warehouses/{warehouse_id}/tables", response_model=list[DataWarehouseTableRead])
async def list_warehouse_tables(
    warehouse_id: str,
    is_active: Optional[bool] = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """列出数据仓库的表"""
    query = select(DataWarehouseTable).where(
        DataWarehouseTable.warehouse_id == warehouse_id
    )

    if is_active is not None:
        query = query.where(DataWarehouseTable.is_active == is_active)

    result = await db.execute(query)
    tables = result.scalars().all()

    return [DataWarehouseTableRead.model_validate(t) for t in tables]


@router.get("/tables/{table_id}", response_model=DataWarehouseTableRead)
async def get_warehouse_table(
    table_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    """获取数据仓库表详情"""
    result = await db.execute(
        select(DataWarehouseTable).where(DataWarehouseTable.id == table_id)
    )
    table = result.scalar_one_or_none()

    if not table:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Table not found",
        )

    return DataWarehouseTableRead.model_validate(table)
