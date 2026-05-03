from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.schemas import MetricCreate, MetricQuery
from app.services.metric_service import MetricService
from app.core.database import get_postgres_session

router = APIRouter()

@router.post("/", response_model=dict, status_code=201)
async def create_metric(
    metric_data: MetricCreate,
    db: AsyncSession = Depends(get_postgres_session)
):
    """记录单个指标值
    
    接收指标数据并存储到数据库中。
    """
    try:
        service = MetricService(db)
        metric = await service.create_metric(metric_data)
        return {
            "success": True,
            "data": metric
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"记录指标失败: {str(e)}")

@router.post("/batch", response_model=dict, status_code=201)
async def create_metrics_batch(
    metrics_data: List[MetricCreate],
    db: AsyncSession = Depends(get_postgres_session)
):
    """批量记录指标值
    
    接收多条指标数据并批量存储到数据库中。
    """
    try:
        service = MetricService(db)
        metrics = await service.create_metrics_batch(metrics_data)
        return {
            "success": True,
            "data": {
                "metrics": metrics,
                "count": len(metrics)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量记录指标失败: {str(e)}")

@router.get("/", response_model=dict)
async def get_metrics(
    name: Optional[str] = Query(None, description="指标名称"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    aggregation: Optional[str] = Query(None, description="聚合方式: sum, avg, min, max, count"),
    interval: Optional[str] = Query(None, description="时间间隔: hour, day, week"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    db: AsyncSession = Depends(get_postgres_session)
):
    """查询指标数据
    
    支持多种过滤条件和聚合方式的指标查询接口。
    """
    try:
        # 默认查询最近 1 小时
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if not end_time:
            end_time = datetime.utcnow()
        
        query = MetricQuery(
            name=name,
            start_time=start_time,
            end_time=end_time,
            aggregation=aggregation,
            interval=interval
        )
        
        service = MetricService(db)
        result = await service.query_metrics(query)
        
        return {
            "success": True,
            "data": {
                "metrics": result["metrics"],
                "aggregated": result.get("aggregated"),
                "total_count": result["total_count"]
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询指标失败: {str(e)}")

@router.get("/names", response_model=dict)
async def get_metric_names(
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取所有指标名称列表"""
    try:
        service = MetricService(db)
        names = await service.get_all_metric_names()
        return {
            "success": True,
            "data": {
                "names": names,
                "total": len(names)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取指标名称失败: {str(e)}")

@router.get("/{metric_id}", response_model=dict)
async def get_metric_by_id(
    metric_id: int,
    db: AsyncSession = Depends(get_postgres_session)
):
    """根据 ID 获取指标值"""
    try:
        service = MetricService(db)
        metric = await service.get_metric_by_id(metric_id)
        if not metric:
            raise HTTPException(status_code=404, detail="指标不存在")
        return {
            "success": True,
            "data": metric
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取指标失败: {str(e)}")

@router.get("/definition/{metric_name}", response_model=dict)
async def get_metric_definition(
    metric_name: str,
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取指标定义信息"""
    try:
        service = MetricService(db)
        definition = await service.get_metric_definition(metric_name)
        if not definition:
            raise HTTPException(status_code=404, detail="指标定义不存在")
        return {
            "success": True,
            "data": definition
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取指标定义失败: {str(e)}")

@router.get("/latest/{metric_name}", response_model=dict)
async def get_latest_metric(
    metric_name: str,
    db: AsyncSession = Depends(get_postgres_session)
):
    """获取指定指标的最新值"""
    try:
        service = MetricService(db)
        latest = await service.get_latest_metric_value(metric_name)
        if not latest:
            raise HTTPException(status_code=404, detail="未找到该指标的最新值")
        return {
            "success": True,
            "data": latest
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取最新指标值失败: {str(e)}")

@router.delete("/cleanup", response_model=dict)
async def cleanup_old_metrics(
    retention_days: int = Query(30, ge=1, description="数据保留天数"),
    db: AsyncSession = Depends(get_postgres_session)
):
    """清理超过保留期的旧指标数据"""
    try:
        service = MetricService(db)
        deleted_count = await service.delete_old_metrics(retention_days)
        return {
            "success": True,
            "data": {
                "deleted_count": deleted_count,
                "retention_days": retention_days
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清理旧指标数据失败: {str(e)}")
