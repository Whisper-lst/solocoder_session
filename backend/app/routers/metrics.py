from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import get_db
from app.models.models import Metric, Service
from app.models.schemas import MetricCreate, MetricResponse, MetricQuery

router = APIRouter(prefix="/api/metrics", tags=["metrics"])

@router.post("/", response_model=MetricResponse, status_code=201)
async def create_metric(
    metric: MetricCreate,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == metric.service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    metric_data = metric.model_dump()
    if not metric_data.get("timestamp"):
        metric_data["timestamp"] = datetime.utcnow()
    
    db_metric = Metric(**metric_data)
    db.add(db_metric)
    await db.commit()
    await db.refresh(db_metric)
    return db_metric

@router.get("/", response_model=List[MetricResponse])
async def get_metrics(
    service_id: Optional[int] = None,
    metric_name: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    query = select(Metric)
    
    if service_id:
        query = query.where(Metric.service_id == service_id)
    if metric_name:
        query = query.where(Metric.name == metric_name)
    if start_time:
        query = query.where(Metric.timestamp >= start_time)
    if end_time:
        query = query.where(Metric.timestamp <= end_time)
    
    query = query.order_by(Metric.timestamp.desc()).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{metric_id}", response_model=MetricResponse)
async def get_metric(
    metric_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Metric).where(Metric.id == metric_id))
    metric = result.scalar_one_or_none()
    
    if not metric:
        raise HTTPException(status_code=404, detail="Metric not found")
    
    return metric

@router.post("/batch", status_code=201)
async def create_metrics_batch(
    metrics: List[MetricCreate],
    db: AsyncSession = Depends(get_db)
):
    service_ids = {m.service_id for m in metrics}
    for service_id in service_ids:
        service_result = await db.execute(
            select(Service).where(Service.id == service_id)
        )
        if not service_result.scalar_one_or_none():
            raise HTTPException(
                status_code=404, 
                detail=f"Service with id {service_id} not found"
            )
    
    now = datetime.utcnow()
    db_metrics = []
    for metric in metrics:
        metric_data = metric.model_dump()
        if not metric_data.get("timestamp"):
            metric_data["timestamp"] = now
        db_metrics.append(Metric(**metric_data))
    
    db.add_all(db_metrics)
    await db.commit()
    return {"created": len(db_metrics)}

@router.get("/service/{service_id}/names")
async def get_metric_names(
    service_id: int,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    result = await db.execute(
        select(Metric.name).where(
            Metric.service_id == service_id
        ).distinct()
    )
    names = [row[0] for row in result.all()]
    return {"metric_names": names}

@router.get("/service/{service_id}/stats")
async def get_metric_stats(
    service_id: int,
    metric_name: str,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db)
):
    if not start_time:
        start_time = datetime.utcnow() - timedelta(hours=24)
    if not end_time:
        end_time = datetime.utcnow()
    
    query = select(
        func.min(Metric.value).label('min'),
        func.max(Metric.value).label('max'),
        func.avg(Metric.value).label('avg'),
        func.count(Metric.value).label('count')
    ).where(
        and_(
            Metric.service_id == service_id,
            Metric.name == metric_name,
            Metric.timestamp >= start_time,
            Metric.timestamp <= end_time
        )
    )
    
    result = await db.execute(query)
    stats = result.one()
    
    return {
        "service_id": service_id,
        "metric_name": metric_name,
        "min": stats.min,
        "max": stats.max,
        "avg": stats.avg,
        "count": stats.count,
        "start_time": start_time,
        "end_time": end_time
    }

@router.post("/query")
async def query_metrics(
    query_params: MetricQuery,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    query = select(Metric)
    
    if query_params.service_id:
        query = query.where(Metric.service_id == query_params.service_id)
    if query_params.metric_name:
        query = query.where(Metric.name == query_params.metric_name)
    if query_params.start_time:
        query = query.where(Metric.timestamp >= query_params.start_time)
    if query_params.end_time:
        query = query.where(Metric.timestamp <= query_params.end_time)
    
    query = query.order_by(Metric.timestamp.desc()).limit(limit)
    
    result = await db.execute(query)
    metrics = result.scalars().all()
    
    return {"metrics": [MetricResponse.model_validate(m) for m in metrics]}
