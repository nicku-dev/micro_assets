"""Production & asset versioning models: templates, assets, asset_versions, production_jobs."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from shared.enums import AssetState, JobStatus, RenderEngine


class Template(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "templates"

    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="abstract", index=True)
    engine: Mapped[str] = mapped_column(
        String(32), nullable=False, default=RenderEngine.REMOTION.value
    )
    entry_path: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_params: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    parameter_schema: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)


class Asset(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "assets"

    idea_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    brief_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("creative_briefs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="motion_video")
    state: Mapped[str] = mapped_column(
        String(32), nullable=False, default=AssetState.BRIEF_READY.value, index=True
    )
    current_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    versions: Mapped[list["AssetVersion"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan", order_by="AssetVersion.version_number"
    )


class AssetVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "asset_versions"
    __table_args__ = (
        UniqueConstraint("asset_id", "version_number", name="uq_asset_version_number"),
        Index("ix_asset_versions_asset_id", "asset_id"),
        Index("ix_asset_versions_state", "state"),
    )

    asset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False
    )
    template_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("templates.id", ondelete="SET NULL"), nullable=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[str] = mapped_column(
        String(32), nullable=False, default=AssetState.QUEUED.value
    )
    render_params: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # All media stored on disk under data/assets/* (never SQLite BLOBs)
    source_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    working_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rendered_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    preview_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    approved_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    asset: Mapped[Asset] = relationship(back_populates="versions")


class ProductionJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "production_jobs"
    __table_args__ = (
        Index("ix_production_jobs_status_created", "status", "created_at"),
    )

    asset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    asset_version_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("asset_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    template_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("templates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    engine: Mapped[str] = mapped_column(
        String(32), nullable=False, default=RenderEngine.REMOTION.value
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=JobStatus.QUEUED.value, index=True
    )
    progress: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    parameters: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    log_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

