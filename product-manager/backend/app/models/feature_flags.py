from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class FeatureFlag(BaseModel):
    __tablename__ = "feature_flags"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    key: Mapped[str] = mapped_column(String(255), index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    flag_type: Mapped[str] = mapped_column(String(20), default="boolean")
    default_value: Mapped[str] = mapped_column(String, default="false")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=100)
    targeting_rules: Mapped[str] = mapped_column(String, default="[]")
    variations: Mapped[str] = mapped_column(String, default="[]")
    tags: Mapped[str] = mapped_column(String, default="[]")
    created_by: Mapped[str] = mapped_column(String(36))


class FeatureFlagSegment(BaseModel):
    __tablename__ = "feature_flag_segments"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    rules: Mapped[str] = mapped_column(String, default="[]")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    match_type: Mapped[str] = mapped_column(String(20), default="all")


class FeatureFlagEnvironment(BaseModel):
    __tablename__ = "feature_flag_environments"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    key: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_production: Mapped[bool] = mapped_column(Boolean, default=False)
    api_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)


class FeatureFlagRolloutHistory(BaseModel):
    __tablename__ = "feature_flag_rollout_history"

    flag_id: Mapped[UUID] = mapped_column(
        ForeignKey("feature_flags.id", ondelete="CASCADE"),
        index=True,
    )
    environment: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(50))
    old_value: Mapped[str | None] = mapped_column(String, nullable=True)
    new_value: Mapped[str] = mapped_column(String)
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=100)
    changed_by: Mapped[str] = mapped_column(String(36))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
