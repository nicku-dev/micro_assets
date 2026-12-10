"""REST API router for Phase 7: Marketplace Operations, Performance Tracking & Analytics."""

from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    ActivityLog,
    Asset,
    AssetVersion,
    Review,
    SalesRecord,
    UploadRecord,
)
from app.schemas.marketplace import (
    ApprovedVersionOption,
    CategoryPerformanceItem,
    CategoryPerformanceResponse,
    MarketplaceAnalyticsOverview,
    MarketplaceComparisonItem,
    MarketplaceComparisonResponse,
    PerformanceCreate,
    PerformanceListResponse,
    PerformanceRecordItem,
    PerformanceUpdate,
    PeriodTrendPoint,
    RejectionAnalyticsResponse,
    RejectionCategoryCount,
    SubmissionAcceptRequest,
    SubmissionCreate,
    SubmissionDetailResponse,
    SubmissionHistoryEvent,
    SubmissionItem,
    SubmissionListResponse,
    SubmissionRejectRequest,
    SubmissionSubmitRequest,
    SubmissionUpdate,
    TopAssetPerformance,
)
from app.services.marketplace_service import (
    ACTIVE_SUBMISSION_STATUSES,
    APPROVED_STATES_FOR_SUBMISSION,
    MANUAL_DATA_DISCLAIMER,
    MarketplaceError,
    create_performance_record,
    create_submission,
    mark_submission_accepted,
    mark_submission_rejected,
    mark_submission_submitted,
    soft_delete_performance_record,
    update_performance_record,
    update_submission,
)
from app.services.review_service import build_media_url
from shared.enums import (
    MarketplaceCode,
    MarketplaceSubmissionStatus,
    ReviewDecision,
)

router = APIRouter(prefix="/api/marketplace", tags=["marketplace"])


def _format_currency_map(totals: dict[str, Decimal]) -> dict[str, str]:
    return {curr: f"{amount:.2f}" for curr, amount in sorted(totals.items())}


def _submission_to_item(db: Session, rec: UploadRecord) -> SubmissionItem:
    version = db.get(AssetVersion, rec.asset_version_id)
    asset = db.get(Asset, rec.asset_id or (version.asset_id if version else None))
    return SubmissionItem(
        id=rec.id,
        asset_id=asset.id if asset else rec.asset_id,
        asset_title=asset.title if asset else "Unknown Asset",
        asset_category=asset.category if asset else "motion_video",
        asset_version_id=rec.asset_version_id,
        version_number=version.version_number if version else 0,
        version_state=version.state if version else "UNKNOWN",
        thumbnail_url=build_media_url("thumbnail", version.thumbnail_path) if version else None,
        preview_url=build_media_url("preview", version.preview_path) if version else None,
        marketplace=rec.marketplace or MarketplaceCode.ADOBE_STOCK.value,
        submission_status=rec.submission_status,
        marketplace_item_id=rec.external_reference,
        submission_date=rec.uploaded_at,
        review_date=rec.review_date,
        acceptance_date=rec.acceptance_date,
        decision_at=rec.decision_at,
        rejection_reason=rec.rejection_reason,
        rejection_category=rec.rejection_category,
        notes=rec.notes,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


def _perf_to_item(db: Session, rec: SalesRecord) -> PerformanceRecordItem:
    version = db.get(AssetVersion, rec.asset_version_id) if rec.asset_version_id else None
    asset = db.get(Asset, rec.asset_id or (version.asset_id if version else None))
    return PerformanceRecordItem(
        id=rec.id,
        submission_id=rec.upload_record_id,
        asset_id=asset.id if asset else rec.asset_id,
        asset_title=asset.title if asset else "Unknown Asset",
        asset_version_id=rec.asset_version_id,
        version_number=version.version_number if version else None,
        marketplace=rec.marketplace or MarketplaceCode.ADOBE_STOCK.value,
        reporting_period=rec.reporting_period or rec.sale_date.strftime("%Y-%m"),
        downloads=rec.units,
        revenue=f"{Decimal(rec.net_revenue):.2f}",
        currency=rec.currency,
        source=rec.source,
        notes=rec.notes,
        recorded_at=rec.sale_date,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


# ==================== APPROVED VERSIONS HELPER ====================


@router.get("/approved-versions", response_model=list[ApprovedVersionOption])
def list_approved_versions_for_submission(
    db: Session = Depends(get_db),
) -> list[ApprovedVersionOption]:
    rows = db.execute(
        select(AssetVersion, Asset)
        .join(Asset, AssetVersion.asset_id == Asset.id)
        .where(AssetVersion.state.in_(APPROVED_STATES_FOR_SUBMISSION))
        .order_by(AssetVersion.created_at.desc())
    ).all()

    options: list[ApprovedVersionOption] = []
    for version, asset in rows:
        existing = db.scalars(
            select(UploadRecord.marketplace).where(
                UploadRecord.asset_version_id == version.id,
                UploadRecord.submission_status.in_(ACTIVE_SUBMISSION_STATUSES),
            )
        ).all()
        options.append(
            ApprovedVersionOption(
                asset_id=asset.id,
                asset_title=asset.title,
                asset_category=asset.category,
                version_id=version.id,
                version_number=version.version_number,
                state=version.state,
                thumbnail_url=build_media_url("thumbnail", version.thumbnail_path),
                existing_marketplaces=[m for m in existing if m],
            )
        )
    return options


# ==================== SUBMISSIONS ====================


@router.get("/submissions", response_model=SubmissionListResponse)
def list_submissions(
    q: str | None = Query(default=None),
    marketplace: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> SubmissionListResponse:
    stmt = (
        select(UploadRecord, Asset)
        .join(AssetVersion, UploadRecord.asset_version_id == AssetVersion.id)
        .join(Asset, AssetVersion.asset_id == Asset.id)
    )

    if marketplace:
        stmt = stmt.where(UploadRecord.marketplace == marketplace.upper())
    if status_filter and status_filter.upper() != "ALL":
        stmt = stmt.where(UploadRecord.submission_status == status_filter.upper())
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Asset.title.ilike(pattern),
                UploadRecord.external_reference.ilike(pattern),
                UploadRecord.id.ilike(pattern),
            )
        )

    if sort == "oldest":
        stmt = stmt.order_by(UploadRecord.created_at.asc())
    elif sort == "title":
        stmt = stmt.order_by(Asset.title.asc(), UploadRecord.created_at.desc())
    else:
        stmt = stmt.order_by(UploadRecord.created_at.desc())

    rows = db.execute(stmt).all()
    total = len(rows)
    start = (page - 1) * page_size
    paged_records = [rec for rec, _ in rows[start : start + page_size]]

    return SubmissionListResponse(
        items=[_submission_to_item(db, r) for r in paged_records],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/submissions",
    response_model=SubmissionItem,
    status_code=status.HTTP_201_CREATED,
)
def create_submission_endpoint(
    payload: SubmissionCreate, db: Session = Depends(get_db)
) -> SubmissionItem:
    try:
        rec = create_submission(
            db,
            asset_version_id=payload.asset_version_id,
            marketplace=payload.marketplace,
            marketplace_item_id=payload.marketplace_item_id,
            notes=payload.notes,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _submission_to_item(db, rec)


@router.get("/submissions/{submission_id}", response_model=SubmissionDetailResponse)
def get_submission_detail(
    submission_id: str, db: Session = Depends(get_db)
) -> SubmissionDetailResponse:
    rec = db.get(UploadRecord, submission_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="Marketplace submission not found.")

    approval_review = db.scalar(
        select(Review)
        .where(
            Review.asset_version_id == rec.asset_version_id,
            Review.decision == ReviewDecision.APPROVED.value,
        )
        .order_by(Review.created_at.desc())
        .limit(1)
    )

    logs = db.scalars(
        select(ActivityLog)
        .where(
            ActivityLog.entity_type == "marketplace_submission",
            ActivityLog.entity_id == rec.id,
        )
        .order_by(ActivityLog.created_at.desc())
    ).all()

    perf_records = db.scalars(
        select(SalesRecord)
        .where(
            SalesRecord.upload_record_id == rec.id,
            SalesRecord.is_deleted.is_(False),
        )
        .order_by(SalesRecord.reporting_period.desc(), SalesRecord.sale_date.desc())
    ).all()

    return SubmissionDetailResponse(
        submission=_submission_to_item(db, rec),
        approval_reviewer=approval_review.reviewer if approval_review else None,
        approval_date=approval_review.reviewed_at if approval_review else None,
        approval_notes=approval_review.notes if approval_review else None,
        status_history=[
            SubmissionHistoryEvent(
                id=l.id,
                action=l.action,
                summary=l.summary,
                actor=l.actor,
                created_at=l.created_at,
            )
            for l in logs
        ],
        performance_history=[_perf_to_item(db, p) for p in perf_records],
        data_disclaimer=MANUAL_DATA_DISCLAIMER,
    )


@router.patch("/submissions/{submission_id}", response_model=SubmissionItem)
def update_submission_endpoint(
    submission_id: str, payload: SubmissionUpdate, db: Session = Depends(get_db)
) -> SubmissionItem:
    try:
        rec = update_submission(
            db,
            submission_id=submission_id,
            submission_status=payload.submission_status,
            marketplace_item_id=payload.marketplace_item_id,
            rejection_category=payload.rejection_category,
            notes=payload.notes,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _submission_to_item(db, rec)


@router.post("/submissions/{submission_id}/submit", response_model=SubmissionItem)
def submit_submission_endpoint(
    submission_id: str,
    payload: SubmissionSubmitRequest,
    db: Session = Depends(get_db),
) -> SubmissionItem:
    try:
        rec = mark_submission_submitted(
            db,
            submission_id=submission_id,
            marketplace_item_id=payload.marketplace_item_id,
            submission_date=payload.submission_date,
            notes=payload.notes,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _submission_to_item(db, rec)


@router.post("/submissions/{submission_id}/accept", response_model=SubmissionItem)
def accept_submission_endpoint(
    submission_id: str,
    payload: SubmissionAcceptRequest,
    db: Session = Depends(get_db),
) -> SubmissionItem:
    try:
        rec = mark_submission_accepted(
            db,
            submission_id=submission_id,
            marketplace_item_id=payload.marketplace_item_id,
            acceptance_date=payload.acceptance_date,
            notes=payload.notes,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _submission_to_item(db, rec)


@router.post("/submissions/{submission_id}/reject", response_model=SubmissionItem)
def reject_submission_endpoint(
    submission_id: str,
    payload: SubmissionRejectRequest,
    db: Session = Depends(get_db),
) -> SubmissionItem:
    try:
        rec = mark_submission_rejected(
            db,
            submission_id=submission_id,
            rejection_reason=payload.rejection_reason,
            rejection_category=payload.rejection_category,
            notes=payload.notes,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _submission_to_item(db, rec)


# ==================== PERFORMANCE ====================


@router.get("/performance", response_model=PerformanceListResponse)
def list_performance_records(
    marketplace: str | None = Query(default=None),
    reporting_period: str | None = Query(default=None),
    submission_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PerformanceListResponse:
    stmt = select(SalesRecord).where(SalesRecord.is_deleted.is_(False))
    if marketplace:
        stmt = stmt.where(SalesRecord.marketplace == marketplace.upper())
    if reporting_period and reporting_period.strip():
        stmt = stmt.where(SalesRecord.reporting_period == reporting_period.strip())
    if submission_id:
        stmt = stmt.where(SalesRecord.upload_record_id == submission_id)

    rows = db.scalars(
        stmt.order_by(SalesRecord.reporting_period.desc(), SalesRecord.sale_date.desc())
    ).all()
    items = [_perf_to_item(db, r) for r in rows]
    return PerformanceListResponse(
        items=items,
        total=len(items),
        data_disclaimer=MANUAL_DATA_DISCLAIMER,
    )


@router.post(
    "/performance",
    response_model=PerformanceRecordItem,
    status_code=status.HTTP_201_CREATED,
)
def create_performance_endpoint(
    payload: PerformanceCreate, db: Session = Depends(get_db)
) -> PerformanceRecordItem:
    try:
        rec = create_performance_record(
            db,
            submission_id=payload.submission_id,
            reporting_period=payload.reporting_period,
            downloads=payload.downloads,
            revenue=payload.revenue,
            currency=payload.currency,
            notes=payload.notes,
            recorded_at=payload.recorded_at,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _perf_to_item(db, rec)


@router.patch("/performance/{record_id}", response_model=PerformanceRecordItem)
def update_performance_endpoint(
    record_id: str, payload: PerformanceUpdate, db: Session = Depends(get_db)
) -> PerformanceRecordItem:
    try:
        rec = update_performance_record(
            db,
            record_id=record_id,
            downloads=payload.downloads,
            revenue=payload.revenue,
            currency=payload.currency,
            notes=payload.notes,
        )
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return _perf_to_item(db, rec)


@router.delete("/performance/{record_id}")
def delete_performance_endpoint(
    record_id: str, db: Session = Depends(get_db)
) -> dict[str, str]:
    try:
        rec = soft_delete_performance_record(db, record_id=record_id)
    except MarketplaceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return {"id": rec.id, "status": "soft_deleted"}


# ==================== ANALYTICS ====================


def _calc_rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round((numerator / denominator) * 100.0, 1)


@router.get("/analytics/overview", response_model=MarketplaceAnalyticsOverview)
def get_marketplace_analytics_overview(
    db: Session = Depends(get_db),
) -> MarketplaceAnalyticsOverview:
    submissions = db.scalars(select(UploadRecord)).all()
    perf_rows = db.scalars(
        select(SalesRecord).where(SalesRecord.is_deleted.is_(False))
    ).all()

    counts = defaultdict(int)
    for s in submissions:
        counts[s.submission_status] += 1

    accepted = counts[MarketplaceSubmissionStatus.ACCEPTED.value]
    rejected = counts[MarketplaceSubmissionStatus.REJECTED.value]
    decided = accepted + rejected

    total_downloads = 0
    revenue_by_currency: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    period_downloads: dict[str, int] = defaultdict(int)
    period_revenue: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: defaultdict(lambda: Decimal("0.00"))
    )
    asset_downloads: dict[str, int] = defaultdict(int)
    asset_revenue: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: defaultdict(lambda: Decimal("0.00"))
    )

    for p in perf_rows:
        period = p.reporting_period or p.sale_date.strftime("%Y-%m")
        curr = p.currency.upper()
        rev = Decimal(p.net_revenue)

        total_downloads += p.units
        revenue_by_currency[curr] += rev
        period_downloads[period] += p.units
        period_revenue[period][curr] += rev

        if p.asset_id:
            asset_downloads[p.asset_id] += p.units
            asset_revenue[p.asset_id][curr] += rev

    trends = [
        PeriodTrendPoint(
            reporting_period=period,
            downloads=period_downloads[period],
            revenue_by_currency=_format_currency_map(period_revenue[period]),
        )
        for period in sorted(period_downloads.keys())
    ]

    top_assets: list[TopAssetPerformance] = []
    for asset_id, dl in sorted(
        asset_downloads.items(), key=lambda kv: kv[1], reverse=True
    )[:10]:
        asset = db.get(Asset, asset_id)
        top_assets.append(
            TopAssetPerformance(
                asset_id=asset_id,
                asset_title=asset.title if asset else asset_id,
                asset_category=asset.category if asset else "motion_video",
                downloads=dl,
                revenue_by_currency=_format_currency_map(asset_revenue[asset_id]),
            )
        )

    return MarketplaceAnalyticsOverview(
        total_submissions=len(submissions),
        ready_submissions=counts[MarketplaceSubmissionStatus.READY.value],
        submitted_submissions=counts[MarketplaceSubmissionStatus.SUBMITTED.value],
        in_review_submissions=counts[MarketplaceSubmissionStatus.IN_REVIEW.value],
        accepted_submissions=accepted,
        rejected_submissions=rejected,
        withdrawn_submissions=counts[MarketplaceSubmissionStatus.WITHDRAWN.value],
        acceptance_rate_percent=_calc_rate(accepted, decided),
        rejection_rate_percent=_calc_rate(rejected, decided),
        total_downloads=total_downloads,
        revenue_by_currency=_format_currency_map(revenue_by_currency),
        trends_by_period=trends,
        top_assets=top_assets,
        data_disclaimer=MANUAL_DATA_DISCLAIMER,
    )


@router.get("/analytics/marketplaces", response_model=MarketplaceComparisonResponse)
def get_marketplace_comparison(
    db: Session = Depends(get_db),
) -> MarketplaceComparisonResponse:
    submissions = db.scalars(select(UploadRecord)).all()
    perf_rows = db.scalars(
        select(SalesRecord).where(SalesRecord.is_deleted.is_(False))
    ).all()

    items: list[MarketplaceComparisonItem] = []
    for mp in (MarketplaceCode.ADOBE_STOCK.value, MarketplaceCode.POND5.value):
        mp_subs = [s for s in submissions if s.marketplace == mp]
        mp_perf = [p for p in perf_rows if p.marketplace == mp]

        in_review = sum(
            1
            for s in mp_subs
            if s.submission_status
            in {
                MarketplaceSubmissionStatus.SUBMITTED.value,
                MarketplaceSubmissionStatus.IN_REVIEW.value,
            }
        )
        accepted = sum(
            1 for s in mp_subs if s.submission_status == MarketplaceSubmissionStatus.ACCEPTED.value
        )
        rejected = sum(
            1 for s in mp_subs if s.submission_status == MarketplaceSubmissionStatus.REJECTED.value
        )
        decided = accepted + rejected

        rev_map: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
        downloads = 0
        for p in mp_perf:
            downloads += p.units
            rev_map[p.currency.upper()] += Decimal(p.net_revenue)

        items.append(
            MarketplaceComparisonItem(
                marketplace=mp,
                total_submissions=len(mp_subs),
                in_review_submissions=in_review,
                accepted_submissions=accepted,
                rejected_submissions=rejected,
                acceptance_rate_percent=_calc_rate(accepted, decided),
                rejection_rate_percent=_calc_rate(rejected, decided),
                total_downloads=downloads,
                revenue_by_currency=_format_currency_map(rev_map),
            )
        )

    return MarketplaceComparisonResponse(
        items=items, data_disclaimer=MANUAL_DATA_DISCLAIMER
    )


@router.get("/analytics/categories", response_model=CategoryPerformanceResponse)
def get_category_analytics(
    db: Session = Depends(get_db),
) -> CategoryPerformanceResponse:
    sub_rows = db.execute(
        select(UploadRecord, Asset).join(
            AssetVersion, UploadRecord.asset_version_id == AssetVersion.id
        ).join(Asset, AssetVersion.asset_id == Asset.id)
    ).all()
    perf_rows = db.execute(
        select(SalesRecord, Asset)
        .join(Asset, SalesRecord.asset_id == Asset.id)
        .where(SalesRecord.is_deleted.is_(False))
    ).all()

    cat_subs: dict[str, int] = defaultdict(int)
    cat_acc: dict[str, int] = defaultdict(int)
    cat_dl: dict[str, int] = defaultdict(int)
    cat_rev: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: defaultdict(lambda: Decimal("0.00"))
    )

    for rec, asset in sub_rows:
        cat_subs[asset.category] += 1
        if rec.submission_status == MarketplaceSubmissionStatus.ACCEPTED.value:
            cat_acc[asset.category] += 1

    for perf, asset in perf_rows:
        cat_dl[asset.category] += perf.units
        cat_rev[asset.category][perf.currency.upper()] += Decimal(perf.net_revenue)

    all_cats = sorted(set(cat_subs.keys()) | set(cat_dl.keys()))
    items = [
        CategoryPerformanceItem(
            category=c,
            submissions=cat_subs[c],
            accepted_submissions=cat_acc[c],
            downloads=cat_dl[c],
            revenue_by_currency=_format_currency_map(cat_rev[c]),
        )
        for c in all_cats
    ]
    items.sort(key=lambda x: x.downloads, reverse=True)
    return CategoryPerformanceResponse(
        items=items, data_disclaimer=MANUAL_DATA_DISCLAIMER
    )


@router.get("/analytics/rejections", response_model=RejectionAnalyticsResponse)
def get_rejection_analytics(
    db: Session = Depends(get_db),
) -> RejectionAnalyticsResponse:
    rejected_rows = db.scalars(
        select(UploadRecord).where(
            UploadRecord.submission_status == MarketplaceSubmissionStatus.REJECTED.value
        )
    ).all()

    total = len(rejected_rows)
    by_cat: dict[str, int] = defaultdict(int)
    by_mp: dict[str, int] = defaultdict(int)

    for r in rejected_rows:
        by_cat[r.rejection_category or "OTHER"] += 1
        by_mp[r.marketplace or "UNKNOWN"] += 1

    cat_items = [
        RejectionCategoryCount(
            category=cat,
            count=cnt,
            percentage=round((cnt / total) * 100.0, 1) if total > 0 else 0.0,
        )
        for cat, cnt in sorted(by_cat.items(), key=lambda kv: kv[1], reverse=True)
    ]

    return RejectionAnalyticsResponse(
        total_rejections=total,
        by_category=cat_items,
        by_marketplace=dict(by_mp),
        data_disclaimer=MANUAL_DATA_DISCLAIMER,
    )

