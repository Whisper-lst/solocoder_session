from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import get_db
from app.models.models import Alert, Service, NotificationChannel
from app.models.schemas import (
    AlertCreate, AlertUpdate, AlertResponse, AlertQuery, AlertStatus,
    NotificationChannelCreate, NotificationChannelUpdate, NotificationChannelResponse
)

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

@router.post("/", response_model=AlertResponse, status_code=201)
async def create_alert(
    alert: AlertCreate,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == alert.service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    db_alert = Alert(
        **alert.model_dump(),
        status=AlertStatus.OPEN.value
    )
    db.add(db_alert)
    await db.commit()
    await db.refresh(db_alert)
    return db_alert

@router.get("/", response_model=List[AlertResponse])
async def get_alerts(
    service_id: Optional[int] = None,
    status: Optional[AlertStatus] = None,
    severity: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    query = select(Alert)
    
    if service_id:
        query = query.where(Alert.service_id == service_id)
    if status:
        query = query.where(Alert.status == status.value)
    if severity:
        query = query.where(Alert.severity == severity)
    if start_time:
        query = query.where(Alert.created_at >= start_time)
    if end_time:
        query = query.where(Alert.created_at <= end_time)
    
    query = query.order_by(Alert.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return alert

@router.put("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: int,
    alert: AlertUpdate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    db_alert = result.scalar_one_or_none()
    
    if not db_alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    update_data = alert.model_dump(exclude_unset=True)
    
    if 'status' in update_data and update_data['status'] == AlertStatus.RESOLVED:
        update_data['resolved_at'] = datetime.utcnow()
    
    for key, value in update_data.items():
        setattr(db_alert, key, value)
    
    await db.commit()
    await db.refresh(db_alert)
    return db_alert

@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.status = AlertStatus.ACKNOWLEDGED.value
    await db.commit()
    await db.refresh(alert)
    return alert

@router.post("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.status = AlertStatus.RESOLVED.value
    alert.resolved_at = datetime.utcnow()
    await db.commit()
    await db.refresh(alert)
    return alert

@router.get("/stats/overview")
async def get_alerts_overview(
    db: AsyncSession = Depends(get_db)
):
    total_count = await db.scalar(select(func.count(Alert.id))) or 0
    
    open_count = await db.scalar(
        select(func.count(Alert.id)).where(Alert.status == AlertStatus.OPEN.value)
    ) or 0
    
    acknowledged_count = await db.scalar(
        select(func.count(Alert.id)).where(Alert.status == AlertStatus.ACKNOWLEDGED.value)
    ) or 0
    
    critical_count = await db.scalar(
        select(func.count(Alert.id)).where(
            and_(
                Alert.severity == "critical",
                Alert.status.in_([AlertStatus.OPEN.value, AlertStatus.ACKNOWLEDGED.value])
            )
        )
    ) or 0
    
    warning_count = await db.scalar(
        select(func.count(Alert.id)).where(
            and_(
                Alert.severity == "warning",
                Alert.status.in_([AlertStatus.OPEN.value, AlertStatus.ACKNOWLEDGED.value])
            )
        )
    ) or 0
    
    return {
        "total_count": total_count,
        "open_count": open_count,
        "acknowledged_count": acknowledged_count,
        "critical_count": critical_count,
        "warning_count": warning_count
    }

@router.post("/channels/", response_model=NotificationChannelResponse, status_code=201)
async def create_notification_channel(
    channel: NotificationChannelCreate,
    db: AsyncSession = Depends(get_db)
):
    db_channel = NotificationChannel(**channel.model_dump())
    db.add(db_channel)
    await db.commit()
    await db.refresh(db_channel)
    return db_channel

@router.get("/channels/", response_model=List[NotificationChannelResponse])
async def get_notification_channels(
    is_enabled: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(NotificationChannel)
    if is_enabled is not None:
        query = query.where(NotificationChannel.is_enabled == is_enabled)
    query = query.order_by(NotificationChannel.created_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()

@router.put("/channels/{channel_id}", response_model=NotificationChannelResponse)
async def update_notification_channel(
    channel_id: int,
    channel: NotificationChannelUpdate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(NotificationChannel).where(NotificationChannel.id == channel_id)
    )
    db_channel = result.scalar_one_or_none()
    
    if not db_channel:
        raise HTTPException(status_code=404, detail="Notification channel not found")
    
    update_data = channel.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_channel, key, value)
    
    await db.commit()
    await db.refresh(db_channel)
    return db_channel

@router.delete("/channels/{channel_id}", status_code=204)
async def delete_notification_channel(
    channel_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(NotificationChannel).where(NotificationChannel.id == channel_id)
    )
    channel = result.scalar_one_or_none()
    
    if not channel:
        raise HTTPException(status_code=404, detail="Notification channel not found")
    
    await db.delete(channel)
    await db.commit()
