from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.session_replay import SessionEvent, SessionRecording, SessionSnapshot
from app.schemas.session_replay import (
    SessionEventCreate,
    SessionEventRead,
    SessionRecordingCreate,
    SessionRecordingRead,
    SessionRecordingUpdate,
    SessionSnapshotCreate,
    SessionSnapshotRead,
)

router = APIRouter()


@router.post("/recordings", response_model=SessionRecordingRead, status_code=status.HTTP_201_CREATED)
async def create_recording(
    recording_data: SessionRecordingCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    recording = SessionRecording(
        project_id=recording_data.project_id,
        session_id=recording_data.session_id,
        user_id=recording_data.user_id,
        user_distinct_id=recording_data.user_distinct_id,
        start_time=recording_data.start_time,
        end_time=recording_data.end_time,
        duration=recording_data.duration,
        event_count=recording_data.event_count,
        page_count=recording_data.page_count,
        pages_visited=(
            recording_data.pages_visited.model_dump_json()
            if recording_data.pages_visited
            else "[]"
        ),
        start_url=recording_data.start_url,
        entry_point=recording_data.entry_point,
        exit_point=recording_data.exit_point,
        user_agent=recording_data.user_agent,
        device_type=recording_data.device_type,
        browser=recording_data.browser,
        browser_version=recording_data.browser_version,
        os=recording_data.os,
        os_version=recording_data.os_version,
        screen_width=recording_data.screen_width,
        screen_height=recording_data.screen_height,
        viewport_width=recording_data.viewport_width,
        viewport_height=recording_data.viewport_height,
        country=recording_data.country,
        region=recording_data.region,
        city=recording_data.city,
        ip_address=recording_data.ip_address,
        is_bookmarked=recording_data.is_bookmarked,
        is_ignored=recording_data.is_ignored,
        notes=recording_data.notes,
        processed=False,
    )
    db.add(recording)
    await db.commit()
    await db.refresh(recording)

    return SessionRecordingRead.model_validate(recording)


@router.get("/recordings", response_model=list[SessionRecordingRead])
async def list_recordings(
    project_id: str,
    user_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    min_duration: int | None = None,
    max_duration: int | None = None,
    device_type: str | None = None,
    browser: str | None = None,
    os: str | None = None,
    country: str | None = None,
    is_bookmarked: bool | None = None,
    is_ignored: bool | None = None,
    processed: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=7)
    if not end_date:
        end_date = datetime.utcnow()

    query = (
        select(SessionRecording)
        .where(SessionRecording.project_id == project_id)
        .where(SessionRecording.start_time >= start_date)
        .where(SessionRecording.start_time <= end_date)
    )

    if user_id:
        query = query.where(SessionRecording.user_id == user_id)
    if min_duration is not None:
        query = query.where(SessionRecording.duration >= min_duration)
    if max_duration is not None:
        query = query.where(SessionRecording.duration <= max_duration)
    if device_type:
        query = query.where(SessionRecording.device_type == device_type)
    if browser:
        query = query.where(SessionRecording.browser == browser)
    if os:
        query = query.where(SessionRecording.os == os)
    if country:
        query = query.where(SessionRecording.country == country)
    if is_bookmarked is not None:
        query = query.where(SessionRecording.is_bookmarked == is_bookmarked)
    if is_ignored is not None:
        query = query.where(SessionRecording.is_ignored == is_ignored)
    if processed is not None:
        query = query.where(SessionRecording.processed == processed)

    query = query.order_by(SessionRecording.start_time.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    recordings = result.scalars().all()

    return [SessionRecordingRead.model_validate(r) for r in recordings]


@router.get("/recordings/{recording_id}", response_model=SessionRecordingRead)
async def get_recording(
    recording_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(
        select(SessionRecording).where(SessionRecording.id == recording_id)
    )
    recording = result.scalar_one_or_none()

    if not recording:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session recording not found",
        )

    return SessionRecordingRead.model_validate(recording)


@router.patch("/recordings/{recording_id}", response_model=SessionRecordingRead)
async def update_recording(
    recording_id: str,
    update_data: SessionRecordingUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(
        select(SessionRecording).where(SessionRecording.id == recording_id)
    )
    recording = result.scalar_one_or_none()

    if not recording:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session recording not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        if value is not None:
            setattr(recording, key, value)

    await db.commit()
    await db.refresh(recording)

    return SessionRecordingRead.model_validate(recording)


@router.post("/recordings/{recording_id}/events", status_code=status.HTTP_201_CREATED)
async def add_session_event(
    recording_id: str,
    event_data: SessionEventCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    event = SessionEvent(
        recording_id=event_data.recording_id,
        event_type=event_data.event_type,
        timestamp=event_data.timestamp,
        time_since_start=event_data.time_since_start,
        data=event_data.data.model_dump_json() if event_data.data else "{}",
        element_selector=event_data.element_selector,
        element_text=event_data.element_text,
        url=event_data.url,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    return SessionEventRead.model_validate(event)


@router.get("/recordings/{recording_id}/events", response_model=list[SessionEventRead])
async def get_recording_events(
    recording_id: str,
    event_type: str | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(SessionEvent).where(SessionEvent.recording_id == recording_id)
    if event_type:
        query = query.where(SessionEvent.event_type == event_type)

    query = query.order_by(SessionEvent.timestamp)

    result = await db.execute(query)
    events = result.scalars().all()

    return [SessionEventRead.model_validate(e) for e in events]


@router.post("/recordings/{recording_id}/snapshots", status_code=status.HTTP_201_CREATED)
async def add_session_snapshot(
    recording_id: str,
    snapshot_data: SessionSnapshotCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    snapshot = SessionSnapshot(
        recording_id=snapshot_data.recording_id,
        type=snapshot_data.type,
        timestamp=snapshot_data.timestamp,
        time_since_start=snapshot_data.time_since_start,
        data=snapshot_data.data,
        checksum=snapshot_data.checksum,
    )
    db.add(snapshot)
    await db.commit()
    await db.refresh(snapshot)

    return SessionSnapshotRead.model_validate(snapshot)


@router.get("/recordings/{recording_id}/snapshots", response_model=list[SessionSnapshotRead])
async def get_recording_snapshots(
    recording_id: str,
    snapshot_type: str | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(SessionSnapshot).where(SessionSnapshot.recording_id == recording_id)
    if snapshot_type:
        query = query.where(SessionSnapshot.type == snapshot_type)

    query = query.order_by(SessionSnapshot.timestamp)

    result = await db.execute(query)
    snapshots = result.scalars().all()

    return [SessionSnapshotRead.model_validate(s) for s in snapshots]


@router.get("/stats/summary", response_model=dict[str, Any])
async def get_replay_stats(
    project_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()

    base_query = select(SessionRecording).where(
        SessionRecording.project_id == project_id,
        SessionRecording.start_time >= start_date,
        SessionRecording.start_time <= end_date,
    )

    count_result = await db.execute(
        select(func.count(SessionRecording.id)).where(
            SessionRecording.project_id == project_id,
            SessionRecording.start_time >= start_date,
            SessionRecording.start_time <= end_date,
        )
    )
    total_recordings = count_result.scalar() or 0

    avg_duration_result = await db.execute(
        select(func.avg(SessionRecording.duration)).where(
            SessionRecording.project_id == project_id,
            SessionRecording.start_time >= start_date,
            SessionRecording.start_time <= end_date,
        )
    )
    avg_duration = avg_duration_result.scalar() or 0

    bookmarked_result = await db.execute(
        select(func.count(SessionRecording.id)).where(
            SessionRecording.project_id == project_id,
            SessionRecording.start_time >= start_date,
            SessionRecording.start_time <= end_date,
            SessionRecording.is_bookmarked == True,
        )
    )
    bookmarked_count = bookmarked_result.scalar() or 0

    device_stats_query = (
        select(
            SessionRecording.device_type,
            func.count(SessionRecording.id).label("count"),
        )
        .where(
            SessionRecording.project_id == project_id,
            SessionRecording.start_time >= start_date,
            SessionRecording.start_time <= end_date,
        )
        .group_by(SessionRecording.device_type)
        .order_by(func.count(SessionRecording.id).desc())
    )

    device_stats_result = await db.execute(device_stats_query)
    device_stats = [
        {"device_type": row.device_type, "count": row.count}
        for row in device_stats_result.all()
    ]

    return {
        "total_recordings": total_recordings,
        "avg_duration_seconds": int(avg_duration),
        "bookmarked_count": bookmarked_count,
        "device_breakdown": device_stats,
        "period": {"start_date": start_date, "end_date": end_date},
    }
