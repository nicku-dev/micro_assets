"""QC, metadata, and human review models: qc_reports, metadata, reviews."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from shared.enums import MetadataStatus, QCStatus


class QCReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "qc_reports"

    asset_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    production_job_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("production_jobs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    technical_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=QCStatus.PENDING.value, index=True
    )
    visual_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="not_checked"
    )

    # Technical QC properties (from FFprobe / FFmpeg)
    file_exists: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    file_readable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    codec: Mapped[str | None] = mapped_column(String(64), nullable=True)
    container_format: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_audio_stream: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    preview_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    checks_detail: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    warnings: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    errors: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssetMetadata(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stored in table `metadata` per master schema specification."""

    __tablename__ = "metadata"

    asset_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MetadataStatus.DRAFT.value, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    marketplace_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    technical_properties: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class Review(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reviews"

    asset_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    qc_report_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("qc_reports.id", ondelete="SET NULL"), nullable=True
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer: Mapped[str] = mapped_column(String(120), nullable=False, default="creative_director")
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

