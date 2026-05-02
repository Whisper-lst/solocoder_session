from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.product_analytics import Event
from app.schemas.product_analytics import (
    EventCreate,
    EventRead,
    FunnelAnalysisResult,
    RetentionAnalysisResult,
    TimeSeriesData,
)

router = APIRouter()


@router.post("/events", status_code=status.HTTP_202_ACCEPTED)
async def capture_event(
    event_data: EventCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    event = Event(
        project_id=event_data.project_id,
        session_id=event_data.session_id,
        user_id=event_data.user_id,
        event_name=event_data.event_name,
        event_type=event_data.event_type or "custom",
        properties=event_data.properties.model_dump_json() if event_data.properties else "{}",
        user_properties=(
            event_data.user_properties.model_dump_json()
            if event_data.user_properties
            else "{}"
        ),
        timestamp=event_data.timestamp or datetime.utcnow(),
        url=event_data.url,
        referrer=event_data.referrer,
        user_agent=event_data.user_agent,
        ip_address=event_data.ip_address,
        screen_resolution=event_data.screen_resolution,
        device_type=event_data.device_type,
        browser=event_data.browser,
        os=event_data.os,
        country=event_data.country,
        region=event_data.region,
        city=event_data.city,
    )
    db.add(event)
    await db.commit()

    return {"status": "accepted", "message": "Event captured successfully"}


@router.post("/events/batch", status_code=status.HTTP_202_ACCEPTED)
async def capture_events_batch(
    events_data: list[EventCreate],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    events = [
        Event(
            project_id=event_data.project_id,
            session_id=event_data.session_id,
            user_id=event_data.user_id,
            event_name=event_data.event_name,
            event_type=event_data.event_type or "custom",
            properties=(
                event_data.properties.model_dump_json() if event_data.properties else "{}"
            ),
            user_properties=(
                event_data.user_properties.model_dump_json()
                if event_data.user_properties
                else "{}"
            ),
            timestamp=event_data.timestamp or datetime.utcnow(),
            url=event_data.url,
            referrer=event_data.referrer,
            user_agent=event_data.user_agent,
            ip_address=event_data.ip_address,
            screen_resolution=event_data.screen_resolution,
            device_type=event_data.device_type,
            browser=event_data.browser,
            os=event_data.os,
            country=event_data.country,
            region=event_data.region,
            city=event_data.city,
        )
        for event_data in events_data
    ]

    db.add_all(events)
    await db.commit()

    return {"status": "accepted", "count": len(events)}


@router.get("/events", response_model=list[EventRead])
async def list_events(
    project_id: str,
    event_name: str | None = None,
    user_id: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(Event).where(Event.project_id == project_id)

    if event_name:
        query = query.where(Event.event_name == event_name)
    if user_id:
        query = query.where(Event.user_id == user_id)
    if start_time:
        query = query.where(Event.timestamp >= start_time)
    if end_time:
        query = query.where(Event.timestamp <= end_time)

    query = query.order_by(Event.timestamp.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    events = result.scalars().all()

    return [EventRead.model_validate(e) for e in events]


@router.get("/metrics/dau", response_model=list[TimeSeriesData])
async def get_daily_active_users(
    project_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()

    query = (
        select(
            func.date(Event.timestamp).label("date"),
            func.count(func.distinct(Event.user_id)).label("count"),
        )
        .where(Event.project_id == project_id)
        .where(Event.timestamp >= start_date)
        .where(Event.timestamp <= end_date)
        .group_by(func.date(Event.timestamp))
        .order_by(func.date(Event.timestamp))
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        TimeSeriesData(timestamp=row.date.isoformat(), value=float(row.count)) for row in rows
    ]


@router.get("/metrics/funnel", response_model=FunnelAnalysisResult)
async def analyze_funnel(
    project_id: str,
    steps: str = Query(..., description="Comma-separated event names"),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()

    step_names = [s.strip() for s in steps.split(",")]

    base_query = (
        select(
            Event.session_id,
            Event.event_name,
            Event.timestamp,
        )
        .where(Event.project_id == project_id)
        .where(Event.timestamp >= start_date)
        .where(Event.timestamp <= end_date)
        .where(Event.event_name.in_(step_names))
        .order_by(Event.session_id, Event.timestamp)
    )

    result = await db.execute(base_query)
    rows = result.all()

    funnel_steps: list[dict[str, Any]] = []
    session_sequences: dict[str, list[str]] = {}

    for row in rows:
        if row.session_id not in session_sequences:
            session_sequences[row.session_id] = []
        if row.event_name not in session_sequences[row.session_id]:
            session_sequences[row.session_id].append(row.event_name)

    for i, step_name in enumerate(step_names):
        reached_count = 0
        for seq in session_sequences.values():
            if step_name in seq[: i + 1]:
                reached_count += 1

        prev_count = funnel_steps[-1]["count"] if i > 0 else reached_count
        conversion_rate = 1.0 if i == 0 else (reached_count / prev_count if prev_count > 0 else 0)

        funnel_steps.append({
            "step": i + 1,
            "event_name": step_name,
            "count": reached_count,
            "conversion_rate_from_start": conversion_rate if i == 0 else (
                reached_count / funnel_steps[0]["count"] if funnel_steps[0]["count"] > 0 else 0
            ),
            "conversion_rate_from_previous": conversion_rate,
        })

    return FunnelAnalysisResult(
        project_id=project_id,
        steps=funnel_steps,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/metrics/retention", response_model=RetentionAnalysisResult)
async def analyze_retention(
    project_id: str,
    start_event: str = "$pageview",
    return_event: str = "$pageview",
    start_date: datetime | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)

    end_date = datetime.utcnow()

    cohort_query = (
        select(
            Event.user_id,
            func.date(func.min(Event.timestamp)).label("cohort_date"),
        )
        .where(Event.project_id == project_id)
        .where(Event.event_name == start_event)
        .where(Event.timestamp >= start_date)
        .where(Event.timestamp <= end_date)
        .group_by(Event.user_id)
    )

    cohort_result = await db.execute(cohort_query)
    cohorts = cohort_result.all()

    cohort_users: dict[str, set[str]] = {}
    for user_id, cohort_date in cohorts:
        cohort_str = cohort_date.isoformat()
        if cohort_str not in cohort_users:
            cohort_users[cohort_str] = set()
        cohort_users[cohort_str].add(str(user_id))

    return_query = (
        select(
            Event.user_id,
            func.date(Event.timestamp).label("return_date"),
        )
        .where(Event.project_id == project_id)
        .where(Event.event_name == return_event)
        .where(Event.timestamp >= start_date)
        .where(Event.timestamp <= end_date)
        .group_by(Event.user_id, func.date(Event.timestamp))
    )

    return_result = await db.execute(return_query)
    return_rows = return_result.all()

    user_return_dates: dict[str, set[str]] = {}
    for user_id, return_date in return_rows:
        user_str = str(user_id)
        if user_str not in user_return_dates:
            user_return_dates[user_str] = set()
        user_return_dates[user_str].add(return_date.isoformat())

    retention_matrix: list[dict[str, Any]] = []

    for cohort_date, users in sorted(cohort_users.items()):
        cohort_size = len(users)
        retention_data: dict[int, int] = {0: cohort_size}

        for user in users:
            if user in user_return_dates:
                for return_date in user_return_dates[user]:
                    from datetime import date

                    cohort_dt = date.fromisoformat(cohort_date)
                    return_dt = date.fromisoformat(return_date)
                    days_diff = (return_dt - cohort_dt).days

                    if days_diff >= 0:
                        week_num = days_diff // 7
                        if week_num not in retention_data:
                            retention_data[week_num] = 0
                        retention_data[week_num] += 1

        retention_rates: list[float] = []
        for week in range(max(retention_data.keys()) + 1):
            if week in retention_data and retention_data[0] > 0:
                retention_rates.append(retention_data[week] / retention_data[0])
            else:
                retention_rates.append(0.0)

        retention_matrix.append({
            "cohort": cohort_date,
            "cohort_size": cohort_size,
            "retention_rates": retention_rates,
        })

    return RetentionAnalysisResult(
        project_id=project_id,
        start_event=start_event,
        return_event=return_event,
        start_date=start_date,
        end_date=end_date,
        retention_matrix=retention_matrix,
    )
