from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import get_db
from app.models.models import Log, Service
from app.models.schemas import LogCreate, LogResponse, LogQuery

router = APIRouter(prefix="/api/logs", tags=["logs"])

@router.post("/", response_model=LogResponse, status_code=201)
async def create_log(
    log: LogCreate,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == log.service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    log_data = log.model_dump()
    if not log_data.get("timestamp"):
        log_data["timestamp"] = datetime.utcnow()
    
    db_log = Log(**log_data)
    db.add(db_log)
    await db.commit()
    await db.refresh(db_log)
    return db_log

@router.get("/", response_model=List[LogResponse])
async def get_logs(
    service_id: Optional[int] = None,
    level: Optional[str] = None,
    search_term: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    query = select(Log)
    
    if service_id:
        query = query.where(Log.service_id == service_id)
    if level:
        query = query.where(Log.level == level.upper())
    if search_term:
        query = query.where(Log.message.ilike(f"%{search_term}%"))
    if start_time:
        query = query.where(Log.timestamp >= start_time)
    if end_time:
        query = query.where(Log.timestamp <= end_time)
    
    query = query.order_by(Log.timestamp.desc()).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{log_id}", response_model=LogResponse)
async def get_log(
    log_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Log).where(Log.id == log_id))
    log = result.scalar_one_or_none()
    
    if not log:
        raise HTTPException(status_code=404, detail="Log not found")
    
    return log

@router.post("/batch", status_code=201)
async def create_logs_batch(
    logs: List[LogCreate],
    db: AsyncSession = Depends(get_db)
):
    service_ids = {log.service_id for log in logs}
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
    db_logs = []
    for log in logs:
        log_data = log.model_dump()
        if not log_data.get("timestamp"):
            log_data["timestamp"] = now
        db_logs.append(Log(**log_data))
    
    db.add_all(db_logs)
    await db.commit()
    return {"created": len(db_logs)}

@router.get("/service/{service_id}/levels")
async def get_log_levels(
    service_id: int,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    result = await db.execute(
        select(
            Log.level,
            func.count(Log.id).label('count')
        ).where(
            Log.service_id == service_id
        ).group_by(Log.level)
    )
    
    levels = {row.level: row.count for row in result.all()}
    return {"levels": levels}

@router.get("/service/{service_id}/stats")
async def get_log_stats(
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
    
    base_query = select(Log).where(Log.service_id == service_id)
    
    if start_time:
        base_query = base_query.where(Log.timestamp >= start_time)
    if end_time:
        base_query = base_query.where(Log.timestamp <= end_time)
    
    count_query = select(func.count()).select_from(base_query.subquery())
    total_count = await db.scalar(count_query) or 0
    
    level_stats = await db.execute(
        select(
            Log.level,
            func.count(Log.id).label('count')
        ).select_from(base_query.subquery()).group_by(Log.level)
    )
    
    levels = {row.level: row.count for row in level_stats.all()}
    
    return {
        "service_id": service_id,
        "total_count": total_count,
        "levels": levels,
        "start_time": start_time,
        "end_time": end_time
    }
