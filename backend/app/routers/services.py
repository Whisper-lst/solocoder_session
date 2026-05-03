from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.models.database import get_db
from app.models.models import Service, Metric, Log, Trace, Alert, SyntheticCheck
from app.models.schemas import (
    ServiceCreate, ServiceUpdate, ServiceResponse, 
    ServiceStatus, ServiceHealth, StatsResponse
)

router = APIRouter(prefix="/api/services", tags=["services"])

@router.post("/", response_model=ServiceResponse, status_code=201)
async def create_service(
    service: ServiceCreate,
    db: AsyncSession = Depends(get_db)
):
    db_service = Service(**service.model_dump())
    db.add(db_service)
    await db.commit()
    await db.refresh(db_service)
    return db_service

@router.get("/", response_model=List[ServiceResponse])
async def get_services(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[ServiceStatus] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Service)
    if status:
        query = query.where(Service.status == status.value)
    query = query.offset(skip).limit(limit).order_by(Service.created_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(
    service_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Service).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return service

@router.put("/{service_id}", response_model=ServiceResponse)
async def update_service(
    service_id: int,
    service: ServiceUpdate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Service).where(Service.id == service_id))
    db_service = result.scalar_one_or_none()
    
    if not db_service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    update_data = service.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_service, key, value)
    
    await db.commit()
    await db.refresh(db_service)
    return db_service

@router.delete("/{service_id}", status_code=204)
async def delete_service(
    service_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Service).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    await db.delete(service)
    await db.commit()

@router.get("/{service_id}/health", response_model=ServiceHealth)
async def get_service_health(
    service_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Service).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    
    alerts_count = await db.scalar(
        select(func.count(Alert.id)).where(
            and_(Alert.service_id == service_id, Alert.status != "resolved")
        )
    ) or 0
    
    check_query = select(SyntheticCheck).where(
        and_(
            SyntheticCheck.service_id == service_id,
            SyntheticCheck.is_enabled == True
        )
    ).order_by(SyntheticCheck.updated_at.desc()).limit(1)
    check_result = await db.execute(check_query)
    last_check = check_result.scalar_one_or_none()
    
    return ServiceHealth(
        service_id=service.id,
        service_name=service.name,
        status=ServiceStatus(service.status),
        uptime_24h=99.9,
        avg_response_time_ms=150.0,
        last_check_time=last_check.updated_at if last_check else None,
        active_alerts_count=alerts_count
    )

@router.get("/stats/overview", response_model=StatsResponse)
async def get_overall_stats(db: AsyncSession = Depends(get_db)):
    total_services = await db.scalar(select(func.count(Service.id))) or 0
    
    services_up = await db.scalar(
        select(func.count(Service.id)).where(Service.status == "up")
    ) or 0
    
    services_down = await db.scalar(
        select(func.count(Service.id)).where(Service.status == "down")
    ) or 0
    
    services_degraded = await db.scalar(
        select(func.count(Service.id)).where(Service.status == "degraded")
    ) or 0
    
    total_alerts = await db.scalar(select(func.count(Alert.id))) or 0
    active_alerts = await db.scalar(
        select(func.count(Alert.id)).where(Alert.status == "open")
    ) or 0
    critical_alerts = await db.scalar(
        select(func.count(Alert.id)).where(
            and_(Alert.severity == "critical", Alert.status == "open")
        )
    ) or 0
    
    total_metrics = await db.scalar(select(func.count(Metric.id))) or 0
    total_logs = await db.scalar(select(func.count(Log.id))) or 0
    total_traces = await db.scalar(select(func.count(Trace.id))) or 0
    
    synthetic_checks_enabled = await db.scalar(
        select(func.count(SyntheticCheck.id)).where(SyntheticCheck.is_enabled == True)
    ) or 0
    
    return StatsResponse(
        total_services=total_services,
        services_up=services_up,
        services_down=services_down,
        services_degraded=services_degraded,
        total_alerts=total_alerts,
        active_alerts=active_alerts,
        critical_alerts=critical_alerts,
        total_metrics=total_metrics,
        total_logs=total_logs,
        total_traces=total_traces,
        synthetic_checks_enabled=synthetic_checks_enabled,
        recent_check_success_rate=98.5
    )
