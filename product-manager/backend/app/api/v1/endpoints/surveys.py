from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.surveys import Survey, SurveyQuestion, SurveyResponse
from app.schemas.surveys import (
    SurveyCreate,
    SurveyQuestionCreate,
    SurveyQuestionRead,
    SurveyRead,
    SurveyResponseCreate,
    SurveyResponseRead,
    SurveyStats,
    SurveyUpdate,
)

router = APIRouter()


@router.post("/", response_model=SurveyRead, status_code=status.HTTP_201_CREATED)
async def create_survey(
    survey_data: SurveyCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    survey = Survey(
        project_id=survey_data.project_id,
        name=survey_data.name,
        title=survey_data.title,
        description=survey_data.description,
        survey_type=survey_data.survey_type,
        status=survey_data.status,
        language=survey_data.language,
        theme=survey_data.theme.model_dump_json() if survey_data.theme else "{}",
        targeting_rules=(
            survey_data.targeting_rules.model_dump_json()
            if survey_data.targeting_rules
            else "[]"
        ),
        trigger_conditions=(
            survey_data.trigger_conditions.model_dump_json()
            if survey_data.trigger_conditions
            else "{}"
        ),
        scheduling=(
            survey_data.scheduling.model_dump_json() if survey_data.scheduling else "{}"
        ),
        start_date=survey_data.start_date,
        end_date=survey_data.end_date,
        max_responses=survey_data.max_responses,
        is_anonymous=survey_data.is_anonymous,
        allow_multiple_responses=survey_data.allow_multiple_responses,
        response_limit_per_user=survey_data.response_limit_per_user,
        thank_you_message=survey_data.thank_you_message,
        redirect_url=survey_data.redirect_url,
        created_by="system",
    )
    db.add(survey)
    await db.commit()
    await db.refresh(survey)

    if survey_data.questions:
        for question_data in survey_data.questions:
            question = SurveyQuestion(
                survey_id=survey.id,
                order=question_data.order,
                question_type=question_data.question_type,
                text=question_data.text,
                description=question_data.description,
                is_required=question_data.is_required,
                options=question_data.options.model_dump_json() if question_data.options else "[]",
                validation=(
                    question_data.validation.model_dump_json()
                    if question_data.validation
                    else "{}"
                ),
                logic=question_data.logic.model_dump_json() if question_data.logic else "{}",
                placeholder=question_data.placeholder,
            )
            db.add(question)
        await db.commit()

    return SurveyRead.model_validate(survey)


@router.get("/", response_model=list[SurveyRead])
async def list_surveys(
    project_id: str,
    status: str | None = None,
    survey_type: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = select(Survey).where(Survey.project_id == project_id)

    if status:
        query = query.where(Survey.status == status)
    if survey_type:
        query = query.where(Survey.survey_type == survey_type)

    query = query.order_by(Survey.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    surveys = result.scalars().all()

    return [SurveyRead.model_validate(s) for s in surveys]


@router.get("/{survey_id}", response_model=SurveyRead)
async def get_survey(
    survey_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(select(Survey).where(Survey.id == survey_id))
    survey = result.scalar_one_or_none()

    if not survey:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Survey not found",
        )

    return SurveyRead.model_validate(survey)


@router.patch("/{survey_id}", response_model=SurveyRead)
async def update_survey(
    survey_id: str,
    update_data: SurveyUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    result = await db.execute(select(Survey).where(Survey.id == survey_id))
    survey = result.scalar_one_or_none()

    if not survey:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Survey not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        if value is not None:
            if key in ["theme", "trigger_conditions", "scheduling"]:
                import json

                setattr(survey, key, json.dumps(value))
            elif key == "targeting_rules":
                import json

                setattr(survey, key, json.dumps(value))
            else:
                setattr(survey, key, value)

    await db.commit()
    await db.refresh(survey)

    return SurveyRead.model_validate(survey)


@router.post("/{survey_id}/questions", response_model=SurveyQuestionRead, status_code=status.HTTP_201_CREATED)
async def add_question(
    survey_id: str,
    question_data: SurveyQuestionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    question = SurveyQuestion(
        survey_id=question_data.survey_id,
        order=question_data.order,
        question_type=question_data.question_type,
        text=question_data.text,
        description=question_data.description,
        is_required=question_data.is_required,
        options=question_data.options.model_dump_json() if question_data.options else "[]",
        validation=(
            question_data.validation.model_dump_json()
            if question_data.validation
            else "{}"
        ),
        logic=question_data.logic.model_dump_json() if question_data.logic else "{}",
        placeholder=question_data.placeholder,
    )
    db.add(question)
    await db.commit()
    await db.refresh(question)

    return SurveyQuestionRead.model_validate(question)


@router.get("/{survey_id}/questions", response_model=list[SurveyQuestionRead])
async def get_survey_questions(
    survey_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    query = (
        select(SurveyQuestion)
        .where(SurveyQuestion.survey_id == survey_id)
        .order_by(SurveyQuestion.order)
    )

    result = await db.execute(query)
    questions = result.scalars().all()

    return [SurveyQuestionRead.model_validate(q) for q in questions]


@router.post("/{survey_id}/responses", response_model=SurveyResponseRead, status_code=status.HTTP_201_CREATED)
async def submit_response(
    survey_id: str,
    response_data: SurveyResponseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    response = SurveyResponse(
        survey_id=response_data.survey_id,
        user_id=response_data.user_id,
        anonymous_id=response_data.anonymous_id,
        session_id=response_data.session_id,
        answers=response_data.answers.model_dump_json(),
        metadata=(
            response_data.metadata.model_dump_json() if response_data.metadata else "{}"
        ),
        device_type=response_data.device_type,
        browser=response_data.browser,
        os=response_data.os,
        country=response_data.country,
        ip_address=response_data.ip_address,
        timestamp=response_data.timestamp or datetime.utcnow(),
        time_spent=response_data.time_spent,
        is_complete=response_data.is_complete,
    )
    db.add(response)
    await db.commit()
    await db.refresh(response)

    return SurveyResponseRead.model_validate(response)


@router.get("/{survey_id}/responses", response_model=list[SurveyResponseRead])
async def get_survey_responses(
    survey_id: str,
    user_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    is_complete: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()

    query = (
        select(SurveyResponse)
        .where(SurveyResponse.survey_id == survey_id)
        .where(SurveyResponse.timestamp >= start_date)
        .where(SurveyResponse.timestamp <= end_date)
    )

    if user_id:
        query = query.where(SurveyResponse.user_id == user_id)
    if is_complete is not None:
        query = query.where(SurveyResponse.is_complete == is_complete)

    query = query.order_by(SurveyResponse.timestamp.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    responses = result.scalars().all()

    return [SurveyResponseRead.model_validate(r) for r in responses]


@router.get("/{survey_id}/stats", response_model=SurveyStats)
async def get_survey_stats(
    survey_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Any:
    count_result = await db.execute(
        select(func.count(SurveyResponse.id)).where(
            SurveyResponse.survey_id == survey_id
        )
    )
    total_responses = count_result.scalar() or 0

    complete_result = await db.execute(
        select(func.count(SurveyResponse.id)).where(
            SurveyResponse.survey_id == survey_id,
            SurveyResponse.is_complete == True,
        )
    )
    complete_responses = complete_result.scalar() or 0

    incomplete_responses = total_responses - complete_responses

    avg_time_result = await db.execute(
        select(func.avg(SurveyResponse.time_spent)).where(
            SurveyResponse.survey_id == survey_id
        )
    )
    avg_time_spent = int(avg_time_result.scalar() or 0)

    last_response_result = await db.execute(
        select(func.max(SurveyResponse.timestamp)).where(
            SurveyResponse.survey_id == survey_id
        )
    )
    last_response_at = last_response_result.scalar()

    return SurveyStats(
        survey_id=survey_id,
        total_responses=total_responses,
        complete_responses=complete_responses,
        incomplete_responses=incomplete_responses,
        avg_time_spent=avg_time_spent,
        response_rate=None,
        nps_score=None,
        csat_score=None,
        last_response_at=last_response_at,
    )
