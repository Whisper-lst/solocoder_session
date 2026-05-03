from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import get_db
from app.models.models import SyntheticCheck, SyntheticCheckResult, Service
from app.models.schemas import (
    SyntheticCheckCreate, SyntheticCheckUpdate, SyntheticCheckResponse,
    SyntheticCheckResultResponse, CheckResultQuery
)

router = APIRouter(prefix="/api/synthetic", tags=["synthetic"])

async def execute_check(check: SyntheticCheck) -> SyntheticCheckResult:
    import aiohttp
    import asyncio
    import time
    
    start_time = time.time()
    is_success = False
    status_code = None
    error_message = None
    
    try:
        if check.type == "http":
            async with aiohttp.ClientSession() as session:
                url = check.target
                method = check.config.get("method", "GET").upper()
                headers = check.config.get("headers", {})
                timeout = aiohttp.ClientTimeout(total=check.timeout_seconds)
                
                async with session.request(
                    method, url, headers=headers, timeout=timeout
                ) as response:
                    status_code = response.status
                    expected_status = check.config.get("expected_status")
                    
                    if expected_status:
                        is_success = status_code == expected_status
                    else:
                        is_success = 200 <= status_code < 400
        
        elif check.type == "ping":
            import platform
            import subprocess
            
            host = check.target
            param = "-n" if platform.system().lower() == "windows" else "-c"
            timeout_param = "-w" if platform.system().lower() == "windows" else "-W"
            
            try:
                result = subprocess.run(
                    ["ping", param, "1", timeout_param, str(check.timeout_seconds), host],
                    capture_output=True,
                    text=True,
                    timeout=check.timeout_seconds + 5
                )
                is_success = result.returncode == 0
            except subprocess.TimeoutExpired:
                error_message = "Ping timeout"
        
        elif check.type == "tcp":
            import socket
            
            parts = check.target.split(":")
            if len(parts) != 2:
                raise ValueError("Invalid TCP target format. Use host:port")
            
            host, port = parts[0], int(parts[1])
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(check.timeout_seconds)
            
            try:
                result = sock.connect_ex((host, port))
                is_success = result == 0
                if not is_success:
                    error_message = f"Connection failed with code {result}"
            finally:
                sock.close()
        
        elif check.type == "dns":
            import dns.resolver
            
            domain = check.target
            record_type = check.config.get("record_type", "A")
            
            resolver = dns.resolver.Resolver()
            resolver.timeout = check.timeout_seconds
            resolver.lifetime = check.timeout_seconds
            
            try:
                answers = resolver.resolve(domain, record_type)
                is_success = len(answers) > 0
            except Exception as e:
                error_message = str(e)
    
    except Exception as e:
        error_message = str(e)
    
    response_time_ms = (time.time() - start_time) * 1000
    
    return SyntheticCheckResult(
        check_id=check.id,
        is_success=is_success,
        response_time_ms=response_time_ms,
        status_code=status_code,
        error_message=error_message,
        metadata={
            "check_type": check.type,
            "target": check.target
        }
    )

@router.post("/", response_model=SyntheticCheckResponse, status_code=201)
async def create_check(
    check: SyntheticCheckCreate,
    db: AsyncSession = Depends(get_db)
):
    service_result = await db.execute(
        select(Service).where(Service.id == check.service_id)
    )
    if not service_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Service not found")
    
    db_check = SyntheticCheck(**check.model_dump())
    db.add(db_check)
    await db.commit()
    await db.refresh(db_check)
    return db_check

@router.get("/", response_model=List[SyntheticCheckResponse])
async def get_checks(
    service_id: Optional[int] = None,
    is_enabled: Optional[bool] = None,
    check_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(SyntheticCheck)
    
    if service_id:
        query = query.where(SyntheticCheck.service_id == service_id)
    if is_enabled is not None:
        query = query.where(SyntheticCheck.is_enabled == is_enabled)
    if check_type:
        query = query.where(SyntheticCheck.type == check_type)
    
    query = query.order_by(SyntheticCheck.created_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{check_id}", response_model=SyntheticCheckResponse)
async def get_check(
    check_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SyntheticCheck).where(SyntheticCheck.id == check_id)
    )
    check = result.scalar_one_or_none()
    
    if not check:
        raise HTTPException(status_code=404, detail="Check not found")
    
    return check

@router.put("/{check_id}", response_model=SyntheticCheckResponse)
async def update_check(
    check_id: int,
    check: SyntheticCheckUpdate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SyntheticCheck).where(SyntheticCheck.id == check_id)
    )
    db_check = result.scalar_one_or_none()
    
    if not db_check:
        raise HTTPException(status_code=404, detail="Check not found")
    
    update_data = check.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_check, key, value)
    
    await db.commit()
    await db.refresh(db_check)
    return db_check

@router.delete("/{check_id}", status_code=204)
async def delete_check(
    check_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SyntheticCheck).where(SyntheticCheck.id == check_id)
    )
    check = result.scalar_one_or_none()
    
    if not check:
        raise HTTPException(status_code=404, detail="Check not found")
    
    await db.delete(check)
    await db.commit()

@router.post("/{check_id}/run", response_model=SyntheticCheckResultResponse)
async def run_check_now(
    check_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SyntheticCheck).where(SyntheticCheck.id == check_id)
    )
    check = result.scalar_one_or_none()
    
    if not check:
        raise HTTPException(status_code=404, detail="Check not found")
    
    check_result = await execute_check(check)
    
    db.add(check_result)
    await db.commit()
    await db.refresh(check_result)
    
    return check_result

@router.get("/{check_id}/results", response_model=List[SyntheticCheckResultResponse])
async def get_check_results(
    check_id: int,
    limit: int = Query(100, ge=1, le=1000),
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    is_success: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    check_result = await db.execute(
        select(SyntheticCheck).where(SyntheticCheck.id == check_id)
    )
    if not check_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Check not found")
    
    query = select(SyntheticCheckResult).where(SyntheticCheckResult.check_id == check_id)
    
    if start_time:
        query = query.where(SyntheticCheckResult.timestamp >= start_time)
    if end_time:
        query = query.where(SyntheticCheckResult.timestamp <= end_time)
    if is_success is not None:
        query = query.where(SyntheticCheckResult.is_success == is_success)
    
    query = query.order_by(SyntheticCheckResult.timestamp.desc()).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{check_id}/stats")
async def get_check_stats(
    check_id: int,
    hours: int = Query(24, ge=1, le=168),
    db: AsyncSession = Depends(get_db)
):
    check_result = await db.execute(
        select(SyntheticCheck).where(SyntheticCheck.id == check_id)
    )
    check = check_result.scalar_one_or_none()
    
    if not check:
        raise HTTPException(status_code=404, detail="Check not found")
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    base_query = select(SyntheticCheckResult).where(
        and_(
            SyntheticCheckResult.check_id == check_id,
            SyntheticCheckResult.timestamp >= start_time
        )
    )
    
    total_count = await db.scalar(
        select(func.count()).select_from(base_query.subquery())
    ) or 0
    
    if total_count == 0:
        return {
            "check_id": check_id,
            "total_count": 0,
            "success_count": 0,
            "failure_count": 0,
            "success_rate": 0,
            "avg_response_time_ms": 0,
            "min_response_time_ms": 0,
            "max_response_time_ms": 0
        }
    
    success_count = await db.scalar(
        select(func.count()).select_from(
            base_query.where(SyntheticCheckResult.is_success == True).subquery()
        )
    ) or 0
    
    stats_query = select(
        func.avg(SyntheticCheckResult.response_time_ms).label('avg'),
        func.min(SyntheticCheckResult.response_time_ms).label('min'),
        func.max(SyntheticCheckResult.response_time_ms).label('max')
    ).select_from(base_query.where(SyntheticCheckResult.is_success == True).subquery())
    
    stats = await db.execute(stats_query)
    stats_row = stats.one()
    
    return {
        "check_id": check_id,
        "total_count": total_count,
        "success_count": success_count,
        "failure_count": total_count - success_count,
        "success_rate": round((success_count / total_count) * 100, 2),
        "avg_response_time_ms": stats_row.avg,
        "min_response_time_ms": stats_row.min,
        "max_response_time_ms": stats_row.max
    }
