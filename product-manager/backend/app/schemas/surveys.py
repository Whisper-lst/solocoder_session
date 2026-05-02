from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, field_validator
from pydantic_core.core_schema import ValidationInfo

try:
    import orjson

    def parse_json(value: str) -> Any:
        return orjson.loads(value)
except ImportError:
    import json

    def parse_json(value: str) -> Any:
        return json.loads(value)


class SurveyQuestionBase(BaseModel):
    order: int
    question_type: str
    text: str
    description: str | None = None
    is_required: bool = True
    options: list[dict[str, Any]] | None = None
    validation: dict[str, Any] | None = None
    logic: dict[str, Any] | None = None
    placeholder: str | None = None


class SurveyQuestionCreate(SurveyQuestionBase):
    survey_id: UUID


class SurveyQuestionRead(SurveyQuestionBase):
    id: UUID
    survey_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("options", "validation", "logic", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {} if info.field_name in ["validation", "logic"] else []
        return v or ({} if info.field_name in ["validation", "logic"] else [])


class SurveyBase(BaseModel):
    name: str
    title: str
    description: str | None = None
    survey_type: str = "nps"
    status: str = "draft"
    language: str = "en"
    theme: dict[str, Any] | None = None
    targeting_rules: list[dict[str, Any]] | None = None
    trigger_conditions: dict[str, Any] | None = None
    scheduling: dict[str, Any] | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    max_responses: int | None = None
    is_anonymous: bool = False
    allow_multiple_responses: bool = False
    response_limit_per_user: int = 1
    thank_you_message: str | None = None
    redirect_url: str | None = None


class SurveyCreate(SurveyBase):
    project_id: UUID
    questions: list[SurveyQuestionBase] | None = None


class SurveyUpdate(BaseModel):
    name: str | None = None
    title: str | None = None
    description: str | None = None
    status: str | None = None
    theme: dict[str, Any] | None = None
    targeting_rules: list[dict[str, Any]] | None = None
    trigger_conditions: dict[str, Any] | None = None
    scheduling: dict[str, Any] | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    max_responses: int | None = None
    thank_you_message: str | None = None
    redirect_url: str | None = None


class SurveyRead(SurveyBase):
    id: UUID
    project_id: UUID
    created_by: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator(
        "theme", "targeting_rules", "trigger_conditions", "scheduling", mode="before"
    )
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return [] if info.field_name == "targeting_rules" else {}
        return v or ([] if info.field_name == "targeting_rules" else {})


class SurveyResponseBase(BaseModel):
    user_id: str | None = None
    anonymous_id: str
    session_id: str | None = None
    answers: dict[str, Any]
    metadata: dict[str, Any] | None = None
    device_type: str | None = None
    browser: str | None = None
    os: str | None = None
    country: str | None = None
    ip_address: str | None = None
    time_spent: int = 0


class SurveyResponseCreate(SurveyResponseBase):
    survey_id: UUID
    timestamp: datetime | None = None
    is_complete: bool = True


class SurveyResponseRead(SurveyResponseBase):
    id: UUID
    survey_id: UUID
    answers: dict[str, Any]
    metadata: dict[str, Any]
    timestamp: datetime
    is_complete: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator("answers", "metadata", mode="before")
    @classmethod
    def parse_json_fields(cls, v: Any, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            try:
                return parse_json(v)
            except Exception:
                return {}
        return v or {}


class SurveyStats(BaseModel):
    survey_id: UUID
    total_responses: int
    complete_responses: int
    incomplete_responses: int
    avg_time_spent: int
    response_rate: float | None = None
    nps_score: float | None = None
    csat_score: float | None = None
    last_response_at: datetime | None = None
