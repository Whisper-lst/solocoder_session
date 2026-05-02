from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.feature_flags import (
    FeatureFlag,
    FeatureFlagEnvironment,
    FeatureFlagSegment,
)
from app.schemas.feature_flags import (
    FeatureFlagCreate,
    FeatureFlagEvaluationRequest,
    FeatureFlagEvaluationResult,
    FeatureFlagRead,
    FeatureFlagSegmentCreate,
    FeatureFlagSegmentRead,
    FeatureFlagUpdate,
)

router = APIRouter()


@router.post("/flags", response_model=FeatureFlagRead, status_code=status.HTTP_201_CREATED)
async def create_feature_flag(
    flag_data: FeatureFlagCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    import secrets

    flag = FeatureFlag(
        project_id=flag_data.project_id,
        key=flag_data.key,
        name=flag_data.name,
        description=flag_data.description,
        flag_type=flag_data.flag_type,
        default_value=flag_data.default_value,
        is_enabled=flag_data.is_enabled,
        rollout_percentage=flag_data.rollout_percentage,
        targeting_rules=(
            flag_data.targeting_rules.model_dump_json() if flag_data.targeting_rules else "[]"
        ),
        variations=(
            flag_data.variations.model_dump_json() if flag_data.variations else "[]"
        ),
        tags=flag_data.tags.model_dump_json() if flag_data.tags else "[]",
        created_by="system",
    )
    db.add(flag)
    await db.commit()
    await db.refresh(flag)

    return FeatureFlagRead.model_validate(flag)


@router.get("/flags", response_model=list[FeatureFlagRead])
async def list_feature_flags(
    project_id: str,
    is_archived: bool = False,
    tag: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = (
        select(FeatureFlag)
        .where(FeatureFlag.project_id == project_id)
        .where(FeatureFlag.is_archived == is_archived)
    )

    query = query.order_by(FeatureFlag.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    flags = result.scalars().all()

    return [FeatureFlagRead.model_validate(f) for f in flags]


@router.get("/flags/{flag_id}", response_model=FeatureFlagRead)
async def get_feature_flag(
    flag_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(select(FeatureFlag).where(FeatureFlag.id == flag_id))
    flag = result.scalar_one_or_none()

    if not flag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature flag not found",
        )

    return FeatureFlagRead.model_validate(flag)


@router.patch("/flags/{flag_id}", response_model=FeatureFlagRead)
async def update_feature_flag(
    flag_id: str,
    update_data: FeatureFlagUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(select(FeatureFlag).where(FeatureFlag.id == flag_id))
    flag = result.scalar_one_or_none()

    if not flag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature flag not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        if value is not None:
            if key in ["targeting_rules", "variations", "tags"]:
                import json

                setattr(flag, key, json.dumps(value))
            else:
                setattr(flag, key, value)

    await db.commit()
    await db.refresh(flag)

    return FeatureFlagRead.model_validate(flag)


@router.delete("/flags/{flag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_feature_flag(
    flag_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    result = await db.execute(select(FeatureFlag).where(FeatureFlag.id == flag_id))
    flag = result.scalar_one_or_none()

    if not flag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature flag not found",
        )

    flag.is_archived = True
    await db.commit()


@router.post("/evaluate", response_model=FeatureFlagEvaluationResult)
async def evaluate_feature_flag(
    eval_request: FeatureFlagEvaluationRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(
        select(FeatureFlag).where(FeatureFlag.key == eval_request.flag_key)
    )
    flag = result.scalar_one_or_none()

    if not flag:
        return FeatureFlagEvaluationResult(
            flag_key=eval_request.flag_key,
            value=False,
            is_enabled=False,
            reason="flag_not_found",
        )

    if not flag.is_enabled:
        return FeatureFlagEvaluationResult(
            flag_key=eval_request.flag_key,
            value=flag.default_value.lower() == "true"
            if flag.flag_type == "boolean"
            else flag.default_value,
            is_enabled=False,
            reason="flag_disabled",
        )

    import hashlib

    hash_input = f"{flag.id}:{eval_request.distinct_id}".encode()
    hash_value = int(hashlib.sha256(hash_input).hexdigest()[:8], 16)
    percentage = (hash_value % 100) + 1

    if percentage > flag.rollout_percentage:
        return FeatureFlagEvaluationResult(
            flag_key=eval_request.flag_key,
            value=flag.default_value.lower() == "true"
            if flag.flag_type == "boolean"
            else flag.default_value,
            is_enabled=False,
            reason="rollout_percentage",
        )

    return FeatureFlagEvaluationResult(
        flag_key=eval_request.flag_key,
        value=True if flag.flag_type == "boolean" else flag.default_value,
        is_enabled=True,
        reason="match",
    )


@router.post("/segments", response_model=FeatureFlagSegmentRead, status_code=status.HTTP_201_CREATED)
async def create_segment(
    segment_data: FeatureFlagSegmentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    segment = FeatureFlagSegment(
        project_id=segment_data.project_id,
        name=segment_data.name,
        description=segment_data.description,
        rules=segment_data.rules.model_dump_json() if segment_data.rules else "[]",
        is_active=segment_data.is_active,
        match_type=segment_data.match_type,
    )
    db.add(segment)
    await db.commit()
    await db.refresh(segment)

    return FeatureFlagSegmentRead.model_validate(segment)


@router.get("/segments", response_model=list[FeatureFlagSegmentRead])
async def list_segments(
    project_id: str,
    is_active: bool | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(FeatureFlagSegment).where(FeatureFlagSegment.project_id == project_id)
    if is_active is not None:
        query = query.where(FeatureFlagSegment.is_active == is_active)

    query = query.order_by(FeatureFlagSegment.created_at.desc())

    result = await db.execute(query)
    segments = result.scalars().all()

    return [FeatureFlagSegmentRead.model_validate(s) for s in segments]
