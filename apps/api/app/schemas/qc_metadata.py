"""Pydantic schemas for Technical QC reports and Metadata Studio (Phase 5)."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from shared.enums import MetadataStatus


class QCReportResponse(BaseModel):
    id: str
    asset_version_id: str
    production_job_id: str | None
    technical_status: str
    visual_status: str
    file_exists: bool
    file_readable: bool
    duration_seconds: float | None
    width: int | None
    height: int | None
    fps: float | None
    codec: str | None
    container_format: str | None
    file_size_bytes: int | None
    has_audio_stream: bool | None
    preview_generated: bool
    checks_detail: dict[str, Any]
    warnings: list[str]
    errors: list[str]
    checked_at: datetime | None
    created_at: datetime


class MetadataUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    keywords: list[str] | None = None
    marketplace_metadata: dict[str, Any] | None = None
    status: MetadataStatus | None = None


class MetadataResponse(BaseModel):
    id: str
    asset_version_id: str
    status: str
    title: str
    description: str | None
    keywords: list[str]
    marketplace_metadata: dict[str, Any]
    technical_properties: dict[str, Any]
    created_at: datetime
    updated_at: datetime

