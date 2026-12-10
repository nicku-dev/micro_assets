"""Pydantic schemas for Dashboard Overview statistics and recent activity."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_ideas: int
    selected_ideas: int
    production_jobs: int
    jobs_rendering: int
    qc_failures: int
    assets_waiting_review: int
    approved_assets: int
    ready_to_upload_assets: int


class ActivityLogItem(BaseModel):
    id: str
    entity_type: str
    entity_id: str | None
    action: str
    summary: str
    details: dict[str, Any] | None
    actor: str
    created_at: datetime


class DashboardOverviewResponse(BaseModel):
    stats: DashboardStats
    recent_activities: list[ActivityLogItem]
    generated_at: datetime

