from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import get_db
from app.models.models import Trace, Service
from app.models.schemas import TraceCreate, TraceResponse, TraceQuery

router = APIRouter(prefix="/api/traces", tags=["traces"])

@router.post("/", response_model=TraceResponse, status_code=201)
async def create_trace(
    trace: TraceCreate,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == trace.service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    db_trace = Trace(**trace.model_dump())
    db.add(db_trace)
    await db.commit()
    await db.refresh(db_trace)
    return db_trace

@router.get("/", response_model=List[TraceResponse])
async def get_traces(
    service_id: Optional[int] = None,
    trace_id: Optional[str] = None,
    operation_name: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_duration_ms: Optional[float] = None,
    status: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    query = select(Trace)
    
    if service_id:
        query = query.where(Trace.service_id == service_id)
    if trace_id:
        query = query.where(Trace.trace_id == trace_id)
    if operation_name:
        query = query.where(Trace.operation_name.ilike(f"%{operation_name}%"))
    if start_time:
        query = query.where(Trace.start_time >= start_time)
    if end_time:
        query = query.where(Trace.start_time <= end_time)
    if min_duration_ms:
        query = query.where(Trace.duration_ms >= min_duration_ms)
    if status:
        query = query.where(Trace.status == status)
    
    query = query.order_by(Trace.start_time.desc()).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{trace_id}", response_model=TraceResponse)
async def get_trace(
    trace_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Trace).where(Trace.id == trace_id))
    trace = result.scalar_one_or_none()
    
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")
    
    return trace

@router.get("/trace/{trace_uuid}")
async def get_trace_by_uuid(
    trace_uuid: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Trace).where(Trace.trace_id == trace_uuid).order_by(Trace.start_time)
    )
    spans = result.scalars().all()
    
    if not spans:
        raise HTTPException(status_code=404, detail="Trace not found")
    
    return {
        "trace_id": trace_uuid,
        "spans": [TraceResponse.model_validate(span) for span in spans],
        "total_duration_ms": sum(span.duration_ms for span in spans)
    }

@router.post("/batch", status_code=201)
async def create_traces_batch(
    traces: List[TraceCreate],
    db: AsyncSession = Depends(get_db)
):
    service_ids = {trace.service_id for trace in traces}
    for service_id in service_ids:
        service_result = await db.execute(
            select(Service).where(Service.id == service_id)
        )
        if not service_result.scalar_one_or_none():
            raise HTTPException(
                status_code=404, 
                detail=f"Service with id {service_id} not found"
            )
    
    db_traces = [Trace(**trace.model_dump()) for trace in traces]
    db.add_all(db_traces)
    await db.commit()
    return {"created": len(db_traces)}

@router.get("/service/{service_id}/stats")
async def get_trace_stats(
    service_id: int,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    base_query = select(Trace).where(Trace.service_id == service_id)
    
    if start_time:
        base_query = base_query.where(Trace.start_time >= start_time)
    if end_time:
        base_query = base_query.where(Trace.start_time <= end_time)
    
    stats_query = select(
        func.count(Trace.id).label('total_count'),
        func.avg(Trace.duration_ms).label('avg_duration_ms'),
        func.min(Trace.duration_ms).label('min_duration_ms'),
        func.max(Trace.duration_ms).label('max_duration_ms'),
        func.count(Trace.trace_id.distinct()).label('distinct_traces')
    ).select_from(base_query.subquery())
    
    stats = await db.execute(stats_query)
    stats_row = stats.one()
    
    operation_stats = await db.execute(
        select(
            Trace.operation_name,
            func.count(Trace.id).label('count'),
            func.avg(Trace.duration_ms).label('avg_duration_ms')
        ).select_from(base_query.subquery()).group_by(Trace.operation_name)
    )
    
    operations = [
        {
            "operation_name": row.operation_name,
            "count": row.count,
            "avg_duration_ms": row.avg_duration_ms
        }
        for row in operation_stats.all()
    ]
    
    return {
        "service_id": service_id,
        "total_count": stats_row.total_count,
        "distinct_traces": stats_row.distinct_traces,
        "avg_duration_ms": stats_row.avg_duration_ms,
        "min_duration_ms": stats_row.min_duration_ms,
        "max_duration_ms": stats_row.max_duration_ms,
        "operations": operations,
        "start_time": start_time,
        "end_time": end_time
    }
