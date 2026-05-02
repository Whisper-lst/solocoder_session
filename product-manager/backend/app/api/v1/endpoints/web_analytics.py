from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.web_analytics import PageView, WebSession
from app.schemas.web_analytics import (
    DailyStats,
    PagePerformance,
    PageViewCreate,
    PageViewRead,
    TrafficSourceStats,
    WebSessionCreate,
    WebSessionRead,
)

router = APIRouter()


@router.post("/pageviews", status_code=status.HTTP_202_ACCEPTED)
async def capture_pageview(
    pageview_data: PageViewCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    referrer_domain = None
    if pageview_data.referrer:
        from urllib.parse import urlparse

        parsed = urlparse(pageview_data.referrer)
        referrer_domain = parsed.netloc

    pageview = PageView(
        project_id=pageview_data.project_id,
        session_id=pageview_data.session_id,
        user_id=pageview_data.user_id,
        page_url=pageview_data.page_url,
        page_title=pageview_data.page_title,
        referrer=pageview_data.referrer,
        referrer_domain=referrer_domain,
        user_agent=pageview_data.user_agent,
        ip_address=pageview_data.ip_address,
        device_type=pageview_data.device_type,
        browser=pageview_data.browser,
        browser_version=pageview_data.browser_version,
        os=pageview_data.os,
        os_version=pageview_data.os_version,
        screen_width=pageview_data.screen_width,
        screen_height=pageview_data.screen_height,
        viewport_width=pageview_data.viewport_width,
        viewport_height=pageview_data.viewport_height,
        country=pageview_data.country,
        region=pageview_data.region,
        city=pageview_data.city,
        language=pageview_data.language,
        time_on_page=pageview_data.time_on_page,
        scroll_depth=pageview_data.scroll_depth,
        timestamp=pageview_data.timestamp or datetime.utcnow(),
        utm_source=pageview_data.utm_source,
        utm_medium=pageview_data.utm_medium,
        utm_campaign=pageview_data.utm_campaign,
        utm_term=pageview_data.utm_term,
        utm_content=pageview_data.utm_content,
    )
    db.add(pageview)
    await db.commit()

    return {"status": "accepted", "message": "Pageview captured successfully"}


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(
    session_data: WebSessionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    referrer_domain = None
    if session_data.referrer:
        from urllib.parse import urlparse

        parsed = urlparse(session_data.referrer)
        referrer_domain = parsed.netloc

    session = WebSession(
        project_id=session_data.project_id,
        session_id=session_data.session_id,
        user_id=session_data.user_id,
        start_time=session_data.start_time,
        end_time=session_data.end_time,
        duration=session_data.duration,
        page_count=session_data.page_count,
        event_count=session_data.event_count,
        pages_visited=(
            session_data.pages_visited.model_dump_json() if session_data.pages_visited else "[]"
        ),
        entry_page=session_data.entry_page,
        exit_page=session_data.exit_page,
        referrer=session_data.referrer,
        referrer_domain=referrer_domain,
        device_type=session_data.device_type,
        browser=session_data.browser,
        os=session_data.os,
        country=session_data.country,
        region=session_data.region,
        is_bounce=session_data.is_bounce,
        is_new_user=session_data.is_new_user,
        is_returning_user=session_data.is_returning_user,
        utm_source=session_data.utm_source,
        utm_medium=session_data.utm_medium,
        utm_campaign=session_data.utm_campaign,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return WebSessionRead.model_validate(session)


@router.get("/pageviews", response_model=list[PageViewRead])
async def list_pageviews(
    project_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page_url: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=7)
    if not end_date:
        end_date = datetime.utcnow()

    query = (
        select(PageView)
        .where(PageView.project_id == project_id)
        .where(PageView.timestamp >= start_date)
        .where(PageView.timestamp <= end_date)
    )

    if page_url:
        query = query.where(PageView.page_url.ilike(f"%{page_url}%"))

    query = query.order_by(PageView.timestamp.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    pageviews = result.scalars().all()

    return [PageViewRead.model_validate(p) for p in pageviews]


@router.get("/sessions", response_model=list[WebSessionRead])
async def list_sessions(
    project_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    user_id: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=7)
    if not end_date:
        end_date = datetime.utcnow()

    query = (
        select(WebSession)
        .where(WebSession.project_id == project_id)
        .where(WebSession.start_time >= start_date)
        .where(WebSession.start_time <= end_date)
    )

    if user_id:
        query = query.where(WebSession.user_id == user_id)

    query = query.order_by(WebSession.start_time.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    sessions = result.scalars().all()

    return [WebSessionRead.model_validate(s) for s in sessions]


@router.get("/metrics/daily", response_model=list[DailyStats])
async def get_daily_metrics(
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
            func.date(WebSession.start_time).label("date"),
            func.count(WebSession.id).label("sessions"),
            func.count(func.distinct(WebSession.user_id)).label("users"),
            func.sum(func.case((WebSession.is_new_user, 1), else_=0)).label("new_users"),
            func.sum(WebSession.page_count).label("pageviews"),
            func.avg(WebSession.duration).label("avg_session_duration"),
            func.avg(func.case((WebSession.is_bounce, 1), else_=0)).label("bounce_rate"),
        )
        .where(WebSession.project_id == project_id)
        .where(WebSession.start_time >= start_date)
        .where(WebSession.start_time <= end_date)
        .group_by(func.date(WebSession.start_time))
        .order_by(func.date(WebSession.start_time))
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        DailyStats(
            date=row.date.isoformat(),
            sessions=row.sessions,
            users=row.users or 0,
            new_users=row.new_users or 0,
            pageviews=row.pageviews or 0,
            avg_session_duration=int(row.avg_session_duration or 0),
            bounce_rate=float(row.bounce_rate or 0),
        )
        for row in rows
    ]


@router.get("/metrics/traffic-sources", response_model=list[TrafficSourceStats])
async def get_traffic_sources(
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
            func.coalesce(WebSession.utm_source, WebSession.referrer_domain, "direct").label(
                "source"
            ),
            func.count(WebSession.id).label("sessions"),
            func.sum(WebSession.page_count).label("pageviews"),
            func.avg(func.case((WebSession.is_bounce, 1), else_=0)).label("bounce_rate"),
            func.avg(WebSession.duration).label("avg_session_duration"),
        )
        .where(WebSession.project_id == project_id)
        .where(WebSession.start_time >= start_date)
        .where(WebSession.start_time <= end_date)
        .group_by(
            func.coalesce(WebSession.utm_source, WebSession.referrer_domain, "direct")
        )
        .order_by(func.count(WebSession.id).desc())
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        TrafficSourceStats(
            source=row.source or "direct",
            sessions=row.sessions,
            pageviews=row.pageviews or 0,
            bounce_rate=float(row.bounce_rate or 0),
            avg_session_duration=int(row.avg_session_duration or 0),
        )
        for row in rows
    ]


@router.get("/metrics/page-performance", response_model=list[PagePerformance])
async def get_page_performance(
    project_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = Query(20, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()

    from sqlalchemy.dialects.postgresql import array_agg

    query = (
        select(
            PageView.page_url,
            func.count(PageView.id).label("pageviews"),
            func.count(func.distinct(PageView.session_id)).label("unique_pageviews"),
            func.avg(PageView.time_on_page).label("avg_time_on_page"),
            func.avg(func.case((PageView.is_bounce, 1), else_=0)).label("bounce_rate"),
            func.avg(func.case((PageView.is_exit, 1), else_=0)).label("exit_rate"),
        )
        .where(PageView.project_id == project_id)
        .where(PageView.timestamp >= start_date)
        .where(PageView.timestamp <= end_date)
        .group_by(PageView.page_url)
        .order_by(func.count(PageView.id).desc())
        .limit(limit)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        PagePerformance(
            page_url=row.page_url,
            pageviews=row.pageviews,
            unique_pageviews=row.unique_pageviews,
            avg_time_on_page=int(row.avg_time_on_page or 0),
            bounce_rate=float(row.bounce_rate or 0),
            exit_rate=float(row.exit_rate or 0),
        )
        for row in rows
    ]
