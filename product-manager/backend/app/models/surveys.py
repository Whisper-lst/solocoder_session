from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Survey(BaseModel):
    __tablename__ = "surveys"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    survey_type: Mapped[str] = mapped_column(String(20), default="nps")
    status: Mapped[str] = mapped_column(String(20), default="draft")
    language: Mapped[str] = mapped_column(String(10), default="en")
    theme: Mapped[str] = mapped_column(String, default="{}")
    targeting_rules: Mapped[str] = mapped_column(String, default="[]")
    trigger_conditions: Mapped[str] = mapped_column(String, default="{}")
    scheduling: Mapped[str] = mapped_column(String, default="{}")
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    max_responses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_anonymous: Mapped[bool] = mapped_column(default=False)
    allow_multiple_responses: Mapped[bool] = mapped_column(default=False)
    response_limit_per_user: Mapped[int] = mapped_column(Integer, default=1)
    thank_you_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    redirect_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    created_by: Mapped[str] = mapped_column(String(36))


class SurveyQuestion(BaseModel):
    __tablename__ = "survey_questions"

    survey_id: Mapped[UUID] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"),
        index=True,
    )
    order: Mapped[int] = mapped_column(Integer)
    question_type: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_required: Mapped[bool] = mapped_column(default=True)
    options: Mapped[str] = mapped_column(String, default="[]")
    validation: Mapped[str] = mapped_column(String, default="{}")
    logic: Mapped[str] = mapped_column(String, default="{}")
    placeholder: Mapped[str | None] = mapped_column(String(500), nullable=True)


class SurveyResponse(BaseModel):
    __tablename__ = "survey_responses"

    survey_id: Mapped[UUID] = mapped_column(
        ForeignKey("surveys.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    anonymous_id: Mapped[str] = mapped_column(String(64), index=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    answers: Mapped[str] = mapped_column(String)
    metadata: Mapped[str] = mapped_column(String, default="{}")
    device_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    browser: Mapped[str | None] = mapped_column(String(50), nullable=True)
    os: Mapped[str | None] = mapped_column(String(50), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    time_spent: Mapped[int] = mapped_column(Integer, default=0)
    is_complete: Mapped[bool] = mapped_column(default=True)
