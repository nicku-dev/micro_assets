"""Pydantic schemas for Phase 7 Marketplace Operations, Performance Tracking & Analytics."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from shared.enums import (
    MarketplaceCode,
    MarketplaceSubmissionStatus,
    RejectionCategory,
)


class ApprovedVersionOption(BaseModel):
    asset_id: str
    asset_title: str
    asset_category: str
    version_id: str
    version_number: int
    state: str
    thumbnail_url: str | None = None
    existing_marketplaces: list[str] = Field(default_factory=list)


class SubmissionCreate(BaseModel):
    asset_version_id: str
    marketplace: MarketplaceCode
    marketplace_item_id: str | None = Field(default=None, max_length=255)
    notes: str | None = None


class SubmissionUpdate(BaseModel):
    submission_status: MarketplaceSubmissionStatus | None = None
    marketplace_item_id: str | None = Field(default=None, max_length=255)
    rejection_category: RejectionCategory | None = None
    notes: str | None = None


class SubmissionSubmitRequest(BaseModel):
    marketplace_item_id: str | None = Field(default=None, max_length=255)
    submission_date: datetime | None = None
    notes: str | None = None


class SubmissionAcceptRequest(BaseModel):
    marketplace_item_id: str | None = Field(default=None, max_length=255)
    acceptance_date: datetime | None = None
    notes: str | None = None


class SubmissionRejectRequest(BaseModel):
    rejection_reason: str = Field(min_length=3, max_length=2000)
    rejection_category: RejectionCategory = RejectionCategory.OTHER
    notes: str | None = None


class SubmissionItem(BaseModel):
    id: str
    asset_id: str | None
    asset_title: str
    asset_category: str
    asset_version_id: str
    version_number: int
    version_state: str
    thumbnail_url: str | None = None
    preview_url: str | None = None
    marketplace: str
    submission_status: str
    marketplace_item_id: str | None = None
    submission_date: datetime | None = None
    review_date: datetime | None = None
    acceptance_date: datetime | None = None
    decision_at: datetime | None = None
    rejection_reason: str | None = None
    rejection_category: str | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class SubmissionListResponse(BaseModel):
    items: list[SubmissionItem]
    total: int
    page: int
    page_size: int


class PerformanceCreate(BaseModel):
    submission_id: str
    reporting_period: str = Field(min_length=4, max_length=32)
    downloads: int = Field(ge=0)
    revenue: Decimal = Field(ge=Decimal("0.00"))
    currency: str = Field(default="USD", min_length=3, max_length=3)
    notes: str | None = None
    recorded_at: datetime | None = None


class PerformanceUpdate(BaseModel):
    downloads: int | None = Field(default=None, ge=0)
    revenue: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    notes: str | None = None


class PerformanceRecordItem(BaseModel):
    id: str
    submission_id: str | None
    asset_id: str | None
    asset_title: str
    asset_version_id: str | None
    version_number: int | None
    marketplace: str
    reporting_period: str
    downloads: int
    revenue: str
    currency: str
    source: str
    notes: str | None
    recorded_at: datetime
    created_at: datetime
    updated_at: datetime


class PerformanceListResponse(BaseModel):
    items: list[PerformanceRecordItem]
    total: int
    data_source: str = "manual_entry"
    data_disclaimer: str


class SubmissionHistoryEvent(BaseModel):
    id: str
    action: str
    summary: str
    actor: str
    created_at: datetime


class SubmissionDetailResponse(BaseModel):
    submission: SubmissionItem
    approval_reviewer: str | None = None
    approval_date: datetime | None = None
    approval_notes: str | None = None
    status_history: list[SubmissionHistoryEvent]
    performance_history: list[PerformanceRecordItem]
    data_source: str = "manual_entry"
    data_disclaimer: str


# ==================== ANALYTICS ====================


class PeriodTrendPoint(BaseModel):
    reporting_period: str
    downloads: int
    revenue_by_currency: dict[str, str]


class TopAssetPerformance(BaseModel):
    asset_id: str
    asset_title: str
    asset_category: str
    downloads: int
    revenue_by_currency: dict[str, str]


class MarketplaceAnalyticsOverview(BaseModel):
    total_submissions: int
    ready_submissions: int
    submitted_submissions: int
    in_review_submissions: int
    accepted_submissions: int
    rejected_submissions: int
    withdrawn_submissions: int
    acceptance_rate_percent: float | None
    rejection_rate_percent: float | None
    total_downloads: int
    revenue_by_currency: dict[str, str]
    trends_by_period: list[PeriodTrendPoint]
    top_assets: list[TopAssetPerformance]
    data_source: str = "manual_entry"
    data_disclaimer: str


class MarketplaceComparisonItem(BaseModel):
    marketplace: str
    total_submissions: int
    in_review_submissions: int
    accepted_submissions: int
    rejected_submissions: int
    acceptance_rate_percent: float | None
    rejection_rate_percent: float | None
    total_downloads: int
    revenue_by_currency: dict[str, str]


class MarketplaceComparisonResponse(BaseModel):
    items: list[MarketplaceComparisonItem]
    data_source: str = "manual_entry"
    data_disclaimer: str


class CategoryPerformanceItem(BaseModel):
    category: str
    submissions: int
    accepted_submissions: int
    downloads: int
    revenue_by_currency: dict[str, str]


class CategoryPerformanceResponse(BaseModel):
    items: list[CategoryPerformanceItem]
    data_source: str = "manual_entry"
    data_disclaimer: str


class RejectionCategoryCount(BaseModel):
    category: str
    count: int
    percentage: float


class RejectionAnalyticsResponse(BaseModel):
    total_rejections: int
    by_category: list[RejectionCategoryCount]
    by_marketplace: dict[str, int]
    data_source: str = "manual_entry"
    data_disclaimer: str

