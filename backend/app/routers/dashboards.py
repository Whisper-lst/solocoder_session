from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import get_db
from app.models.models import Dashboard
from app.models.schemas import (
    DashboardCreate, DashboardUpdate, DashboardResponse
)

router = APIRouter(prefix="/api/dashboards", tags=["dashboards"])

@router.post("/", response_model=DashboardResponse, status_code=201)
async def create_dashboard(
    dashboard: DashboardCreate,
    db: AsyncSession = Depends(get_db)
):
    db_dashboard = Dashboard(**dashboard.model_dump())
    db.add(db_dashboard)
    await db.commit()
    await db.refresh(db_dashboard)
    return db_dashboard

@router.get("/", response_model=List[DashboardResponse])
async def get_dashboards(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_public: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Dashboard)
    if is_public is not None:
        query = query.where(Dashboard.is_public == is_public)
    query = query.offset(skip).limit(limit).order_by(Dashboard.created_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{dashboard_id}", response_model=DashboardResponse)
async def get_dashboard(
    dashboard_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dashboard).where(Dashboard.id == dashboard_id))
    dashboard = result.scalar_one_or_none()
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    return dashboard

@router.put("/{dashboard_id}", response_model=DashboardResponse)
async def update_dashboard(
    dashboard_id: int,
    dashboard: DashboardUpdate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dashboard).where(Dashboard.id == dashboard_id))
    db_dashboard = result.scalar_one_or_none()
    
    if not db_dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    update_data = dashboard.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_dashboard, key, value)
    
    await db.commit()
    await db.refresh(db_dashboard)
    return db_dashboard

@router.delete("/{dashboard_id}", status_code=204)
async def delete_dashboard(
    dashboard_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dashboard).where(Dashboard.id == dashboard_id))
    dashboard = result.scalar_one_or_none()
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    await db.delete(dashboard)
    await db.commit()

@router.post("/{dashboard_id}/duplicate", response_model=DashboardResponse, status_code=201)
async def duplicate_dashboard(
    dashboard_id: int,
    new_name: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dashboard).where(Dashboard.id == dashboard_id))
    original = result.scalar_one_or_none()
    
    if not original:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    new_dashboard = Dashboard(
        name=new_name,
        description=original.description,
        layout=original.layout,
        widgets=original.widgets,
        is_public=original.is_public
    )
    db.add(new_dashboard)
    await db.commit()
    await db.refresh(new_dashboard)
    return new_dashboard
