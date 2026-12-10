"""Dashboard overview router backed by live SQLite queries."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityLog, AssetVersion, Idea, ProductionJob, QCReport
from app.schemas.dashboard import (
    ActivityLogItem,
    DashboardOverviewResponse,
    DashboardStats,
)
from shared.enums import AssetState, JobStatus, QCStatus

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(
    activity_limit: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    total_ideas = db.scalar(select(func.count()).select_from(Idea)) or 0
    selected_ideas = (
        db.scalar(
            select(func.count()).select_from(Idea).where(Idea.selected.is_(True))
        )
        or 0
    )
    production_jobs = db.scalar(select(func.count()).select_from(ProductionJob)) or 0
    jobs_rendering = (
        db.scalar(
            select(func.count())
            .select_from(ProductionJob)
            .where(ProductionJob.status == JobStatus.RUNNING.value)
        )
        or 0
    )
    qc_failures = (
        db.scalar(
            select(func.count())
            .select_from(QCReport)
            .where(QCReport.technical_status == QCStatus.FAILED.value)
        )
        or 0
    )
    assets_waiting_review = (
        db.scalar(
            select(func.count())
            .select_from(AssetVersion)
            .where(AssetVersion.state == AssetState.NEEDS_REVIEW.value)
        )
        or 0
    )
    approved_assets = (
        db.scalar(
            select(func.count())
            .select_from(AssetVersion)
            .where(AssetVersion.state == AssetState.APPROVED.value)
        )
        or 0
    )
    ready_to_upload_assets = (
        db.scalar(
            select(func.count())
            .select_from(AssetVersion)
            .where(AssetVersion.state == AssetState.READY_TO_UPLOAD.value)
        )
        or 0
    )

    activities = db.scalars(
        select(ActivityLog)
        .order_by(ActivityLog.created_at.desc())
        .limit(activity_limit)
    ).all()

    return DashboardOverviewResponse(
        stats=DashboardStats(
            total_ideas=total_ideas,
            selected_ideas=selected_ideas,
            production_jobs=production_jobs,
            jobs_rendering=jobs_rendering,
            qc_failures=qc_failures,
            assets_waiting_review=assets_waiting_review,
            approved_assets=approved_assets,
            ready_to_upload_assets=ready_to_upload_assets,
        ),
        recent_activities=[
            ActivityLogItem(
                id=a.id,
                entity_type=a.entity_type,
                entity_id=a.entity_id,
                action=a.action,
                summary=a.summary,
                details=a.details,
                actor=a.actor,
                created_at=a.created_at,
            )
            for a in activities
        ],
        generated_at=datetime.now(timezone.utc),
    )

