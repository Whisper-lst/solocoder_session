from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.data_pipeline import (
    Pipeline,
    PipelineDestination,
    PipelineRun,
    PipelineSource,
    PipelineTransformation,
)
from app.schemas.data_pipeline import (
    PipelineCreate,
    PipelineDestinationCreate,
    PipelineDestinationRead,
    PipelineRead,
    PipelineRunCreate,
    PipelineRunRead,
    PipelineSourceCreate,
    PipelineSourceRead,
    PipelineTransformationCreate,
    PipelineTransformationRead,
    PipelineUpdate,
)

router = APIRouter()


@router.post("/pipelines", response_model=PipelineRead, status_code=status.HTTP_201_CREATED)
async def create_pipeline(
    pipeline_data: PipelineCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    pipeline = Pipeline(
        project_id=pipeline_data.project_id,
        name=pipeline_data.name,
        description=pipeline_data.description,
        pipeline_type=pipeline_data.pipeline_type,
        status=pipeline_data.status,
        version=pipeline_data.version,
        config=pipeline_data.config.model_dump_json() if pipeline_data.config else "{}",
        source_config=(
            pipeline_data.source_config.model_dump_json()
            if pipeline_data.source_config
            else "{}"
        ),
        transform_config=(
            pipeline_data.transform_config.model_dump_json()
            if pipeline_data.transform_config
            else "[]"
        ),
        destination_config=(
            pipeline_data.destination_config.model_dump_json()
            if pipeline_data.destination_config
            else "{}"
        ),
        error_handling=(
            pipeline_data.error_handling.model_dump_json()
            if pipeline_data.error_handling
            else "{}"
        ),
        retry_policy=(
            pipeline_data.retry_policy.model_dump_json()
            if pipeline_data.retry_policy
            else "{}"
        ),
        schedule_type=pipeline_data.schedule_type,
        cron_expression=pipeline_data.cron_expression,
        is_active=pipeline_data.is_active,
        created_by="system",
    )
    db.add(pipeline)
    await db.commit()
    await db.refresh(pipeline)

    return PipelineRead.model_validate(pipeline)


@router.get("/pipelines", response_model=list[PipelineRead])
async def list_pipelines(
    project_id: str,
    pipeline_type: str | None = None,
    status: str | None = None,
    is_active: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(Pipeline).where(Pipeline.project_id == project_id)

    if pipeline_type:
        query = query.where(Pipeline.pipeline_type == pipeline_type)
    if status:
        query = query.where(Pipeline.status == status)
    if is_active is not None:
        query = query.where(Pipeline.is_active == is_active)

    query = query.order_by(Pipeline.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    pipelines = result.scalars().all()

    return [PipelineRead.model_validate(p) for p in pipelines]


@router.get("/pipelines/{pipeline_id}", response_model=PipelineRead)
async def get_pipeline(
    pipeline_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()

    if not pipeline:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pipeline not found",
        )

    return PipelineRead.model_validate(pipeline)


@router.patch("/pipelines/{pipeline_id}", response_model=PipelineRead)
async def update_pipeline(
    pipeline_id: str,
    update_data: PipelineUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()

    if not pipeline:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pipeline not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        if value is not None:
            if key in [
                "config",
                "source_config",
                "destination_config",
                "error_handling",
                "retry_policy",
            ]:
                import json

                setattr(pipeline, key, json.dumps(value))
            elif key == "transform_config":
                import json

                setattr(pipeline, key, json.dumps(value))
            else:
                setattr(pipeline, key, value)

    pipeline.version += 1
    await db.commit()
    await db.refresh(pipeline)

    return PipelineRead.model_validate(pipeline)


@router.post("/pipelines/{pipeline_id}/run", response_model=PipelineRunRead, status_code=status.HTTP_202_ACCEPTED)
async def trigger_pipeline_run(
    pipeline_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    import secrets

    run = PipelineRun(
        pipeline_id=pipeline_id,
        run_id="run_" + secrets.token_urlsafe(16),
        status="pending",
        trigger_type="manual",
        start_time=datetime.utcnow(),
        trigger_by="system",
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    return PipelineRunRead.model_validate(run)


@router.get("/pipelines/{pipeline_id}/runs", response_model=list[PipelineRunRead])
async def get_pipeline_runs(
    pipeline_id: str,
    status: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()

    query = (
        select(PipelineRun)
        .where(PipelineRun.pipeline_id == pipeline_id)
        .where(PipelineRun.start_time >= start_date)
        .where(PipelineRun.start_time <= end_date)
    )

    if status:
        query = query.where(PipelineRun.status == status)

    query = query.order_by(PipelineRun.start_time.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    runs = result.scalars().all()

    return [PipelineRunRead.model_validate(r) for r in runs]


@router.post("/sources", response_model=PipelineSourceRead, status_code=status.HTTP_201_CREATED)
async def create_source(
    source_data: PipelineSourceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    source = PipelineSource(
        project_id=source_data.project_id,
        name=source_data.name,
        source_type=source_data.source_type,
        description=source_data.description,
        config=source_data.config.model_dump_json() if source_data.config else "{}",
        credentials=(
            source_data.credentials.model_dump_json() if source_data.credentials else "{}"
        ),
        is_active=source_data.is_active,
        sync_status="idle",
    )
    db.add(source)
    await db.commit()
    await db.refresh(source)

    return PipelineSourceRead.model_validate(source)


@router.get("/sources", response_model=list[PipelineSourceRead])
async def list_sources(
    project_id: str,
    source_type: str | None = None,
    is_active: bool | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(PipelineSource).where(PipelineSource.project_id == project_id)

    if source_type:
        query = query.where(PipelineSource.source_type == source_type)
    if is_active is not None:
        query = query.where(PipelineSource.is_active == is_active)

    query = query.order_by(PipelineSource.created_at.desc())

    result = await db.execute(query)
    sources = result.scalars().all()

    return [PipelineSourceRead.model_validate(s) for s in sources]


@router.post("/destinations", response_model=PipelineDestinationRead, status_code=status.HTTP_201_CREATED)
async def create_destination(
    dest_data: PipelineDestinationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    destination = PipelineDestination(
        project_id=dest_data.project_id,
        name=dest_data.name,
        destination_type=dest_data.destination_type,
        description=dest_data.description,
        config=dest_data.config.model_dump_json() if dest_data.config else "{}",
        credentials=(
            dest_data.credentials.model_dump_json() if dest_data.credentials else "{}"
        ),
        is_active=dest_data.is_active,
        batch_size=dest_data.batch_size,
        max_retries=dest_data.max_retries,
    )
    db.add(destination)
    await db.commit()
    await db.refresh(destination)

    return PipelineDestinationRead.model_validate(destination)


@router.get("/destinations", response_model=list[PipelineDestinationRead])
async def list_destinations(
    project_id: str,
    destination_type: str | None = None,
    is_active: bool | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(PipelineDestination).where(PipelineDestination.project_id == project_id)

    if destination_type:
        query = query.where(PipelineDestination.destination_type == destination_type)
    if is_active is not None:
        query = query.where(PipelineDestination.is_active == is_active)

    query = query.order_by(PipelineDestination.created_at.desc())

    result = await db.execute(query)
    destinations = result.scalars().all()

    return [PipelineDestinationRead.model_validate(d) for d in destinations]


@router.post("/transformations", response_model=PipelineTransformationRead, status_code=status.HTTP_201_CREATED)
async def create_transformation(
    trans_data: PipelineTransformationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    transformation = PipelineTransformation(
        project_id=trans_data.project_id,
        name=trans_data.name,
        description=trans_data.description,
        transformation_type=trans_data.transformation_type,
        script_language=trans_data.script_language,
        script_content=trans_data.script_content,
        config=trans_data.config.model_dump_json() if trans_data.config else "{}",
        is_active=trans_data.is_active,
        version=trans_data.version,
    )
    db.add(transformation)
    await db.commit()
    await db.refresh(transformation)

    return PipelineTransformationRead.model_validate(transformation)


@router.get("/transformations", response_model=list[PipelineTransformationRead])
async def list_transformations(
    project_id: str,
    transformation_type: str | None = None,
    is_active: bool | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(PipelineTransformation).where(
        PipelineTransformation.project_id == project_id
    )

    if transformation_type:
        query = query.where(
            PipelineTransformation.transformation_type == transformation_type
        )
    if is_active is not None:
        query = query.where(PipelineTransformation.is_active == is_active)

    query = query.order_by(PipelineTransformation.created_at.desc())

    result = await db.execute(query)
    transformations = result.scalars().all()

    return [PipelineTransformationRead.model_validate(t) for t in transformations]
