"""Pydantic schemas for Review Center queue, detail, version history, and approval decisions."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.qc_metadata import MetadataResponse, QCReportResponse


class ReviewQueueItem(BaseModel):
    asset_id: str
    asset_title: str
    asset_slug: str
    version_id: str
    version_number: int
    version_state: str
    thumbnail_url: str | None = None
    preview_url: str | None = None
    production_date: datetime
    duration_seconds: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    codec: str | None = None
    technical_qc_status: str
    visual_qc_status: str
    metadata_status: str
    latest_review_decision: str | None = None
    latest_review_notes: str | None = None


class ReviewQueueResponse(BaseModel):
    items: list[ReviewQueueItem]
    total: int
    page: int
    page_size: int


class ReviewRecordResponse(BaseModel):
    id: str
    asset_version_id: str
    qc_report_id: str | None
    decision: str
    notes: str | None
    reviewer: str
    reviewed_at: datetime | None
    created_at: datetime


class VersionHistoryItem(BaseModel):
    version_id: str
    version_number: int
    state: str
    created_at: datetime
    rendered_path: str | None = None
    rendered_url: str | None = None
    preview_url: str | None = None
    approved_path: str | None = None
    approved_url: str | None = None
    thumbnail_url: str | None = None
    technical_qc_status: str
    visual_qc_status: str
    metadata_status: str
    metadata_updated_at: datetime | None = None
    reviews: list[ReviewRecordResponse]


class CreativeBriefSummary(BaseModel):
    id: str
    title: str
    concept: str
    visual_style: str
    color_palette: list[str]
    motion_type: str
    duration_seconds: float
    width: int
    height: int
    fps: int
    aspect_ratio: str
    loop_required: bool
    output_format: str


class ReviewDetailResponse(BaseModel):
    asset_id: str
    asset_title: str
    asset_slug: str
    asset_category: str
    asset_state: str
    version_id: str
    version_number: int
    version_state: str
    version_created_at: datetime
    render_params: dict[str, Any]
    preview_url: str | None = None
    rendered_url: str | None = None
    approved_url: str | None = None
    thumbnail_url: str | None = None
    rendered_path: str | None = None
    approved_path: str | None = None
    brief: CreativeBriefSummary | None = None
    qc_report: QCReportResponse | None = None
    metadata: MetadataResponse | None = None
    metadata_validation_issues: list[str]
    can_approve: bool
    approval_block_reasons: list[str]
    reviews: list[ReviewRecordResponse]
    version_history: list[VersionHistoryItem]


class ApproveRequest(BaseModel):
    notes: str | None = None
    reviewer: str = Field(default="creative_director", min_length=1, max_length=120)
    visual_qc_status: str | None = Field(default=None)


class RejectRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)
    reviewer: str = Field(default="creative_director", min_length=1, max_length=120)
    visual_qc_status: str | None = Field(default=None)


class RevisionRequest(BaseModel):
    notes: str = Field(min_length=3, max_length=2000)
    reviewer: str = Field(default="creative_director", min_length=1, max_length=120)
    visual_qc_status: str | None = Field(default=None)


class ReviewActionResponse(BaseModel):
    review: ReviewRecordResponse
    asset_id: str
    asset_version_id: str
    new_state: str
    approved_path: str | None = None

