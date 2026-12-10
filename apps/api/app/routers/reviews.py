"""REST API router for Review Center & Human Approval Workflow (Phase 6)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Asset, AssetVersion, CreativeBrief, Review
from app.routers.qc_metadata import _meta_to_response, _qc_to_response
from app.schemas.review import (
    ApproveRequest,
    CreativeBriefSummary,
    RejectRequest,
    ReviewActionResponse,
    ReviewDetailResponse,
    ReviewQueueItem,
    ReviewQueueResponse,
    ReviewRecordResponse,
    RevisionRequest,
    VersionHistoryItem,
)
from app.services.review_service import (
    ReviewError,
    approve_version,
    build_media_url,
    get_latest_qc_report,
    get_version_metadata,
    mark_version_ready_to_upload,
    reject_version,
    request_revision_for_version,
    validate_metadata_for_approval,
)
from shared.enums import AssetState, QCStatus

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


def _review_to_response(r: Review) -> ReviewRecordResponse:
    return ReviewRecordResponse(
        id=r.id,
        asset_version_id=r.asset_version_id,
        qc_report_id=r.qc_report_id,
        decision=r.decision,
        notes=r.notes,
        reviewer=r.reviewer,
        reviewed_at=r.reviewed_at,
        created_at=r.created_at,
    )


def _build_version_history(db: Session, asset_id: str) -> list[VersionHistoryItem]:
    versions = db.scalars(
        select(AssetVersion)
        .where(AssetVersion.asset_id == asset_id)
        .order_by(AssetVersion.version_number.desc())
    ).all()

    history: list[VersionHistoryItem] = []
    for v in versions:
        qc = get_latest_qc_report(db, v.id)
        meta = get_version_metadata(db, v.id)
        reviews = db.scalars(
            select(Review)
            .where(Review.asset_version_id == v.id)
            .order_by(Review.created_at.desc())
        ).all()
        history.append(
            VersionHistoryItem(
                version_id=v.id,
                version_number=v.version_number,
                state=v.state,
                created_at=v.created_at,
                rendered_path=v.rendered_path,
                rendered_url=build_media_url("rendered", v.rendered_path),
                preview_url=build_media_url("preview", v.preview_path),
                approved_path=v.approved_path,
                approved_url=build_media_url("approved", v.approved_path),
                thumbnail_url=build_media_url("thumbnail", v.thumbnail_path),
                technical_qc_status=qc.technical_status if qc else "pending",
                visual_qc_status=qc.visual_status if qc else "not_checked",
                metadata_status=meta.status if meta else "missing",
                metadata_updated_at=meta.updated_at if meta else None,
                reviews=[_review_to_response(r) for r in reviews],
            )
        )
    return history


@router.get("/queue", response_model=ReviewQueueResponse)
def list_review_queue(
    q: str | None = Query(default=None),
    status_filter: str = Query(default="NEEDS_REVIEW", alias="status"),
    qc_status: str | None = Query(default=None),
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ReviewQueueResponse:
    stmt = select(AssetVersion, Asset).join(Asset, AssetVersion.asset_id == Asset.id)

    if status_filter and status_filter.upper() != "ALL":
        stmt = stmt.where(AssetVersion.state == status_filter.upper())

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Asset.title.ilike(pattern),
                Asset.slug.ilike(pattern),
                Asset.id.ilike(pattern),
                AssetVersion.id.ilike(pattern),
            )
        )

    if sort == "oldest":
        stmt = stmt.order_by(AssetVersion.created_at.asc())
    elif sort == "title":
        stmt = stmt.order_by(Asset.title.asc(), AssetVersion.version_number.desc())
    else:
        stmt = stmt.order_by(AssetVersion.created_at.desc())

    rows = db.execute(stmt).all()

    enriched: list[ReviewQueueItem] = []
    for version, asset in rows:
        qc = get_latest_qc_report(db, version.id)
        tech_qc = qc.technical_status if qc else "pending"
        if qc_status and tech_qc != qc_status.lower():
            continue

        meta = get_version_metadata(db, version.id)
        latest_review = db.scalar(
            select(Review)
            .where(Review.asset_version_id == version.id)
            .order_by(Review.created_at.desc())
            .limit(1)
        )
        enriched.append(
            ReviewQueueItem(
                asset_id=asset.id,
                asset_title=asset.title,
                asset_slug=asset.slug,
                version_id=version.id,
                version_number=version.version_number,
                version_state=version.state,
                thumbnail_url=build_media_url("thumbnail", version.thumbnail_path),
                preview_url=build_media_url("preview", version.preview_path),
                production_date=version.created_at,
                duration_seconds=qc.duration_seconds if qc else None,
                width=qc.width if qc else None,
                height=qc.height if qc else None,
                fps=qc.fps if qc else None,
                codec=qc.codec if qc else None,
                technical_qc_status=tech_qc,
                visual_qc_status=qc.visual_status if qc else "not_checked",
                metadata_status=meta.status if meta else "missing",
                latest_review_decision=latest_review.decision if latest_review else None,
                latest_review_notes=latest_review.notes if latest_review else None,
            )
        )

    total = len(enriched)
    start = (page - 1) * page_size
    paged = enriched[start : start + page_size]

    return ReviewQueueResponse(
        items=paged,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/versions/{version_id}", response_model=ReviewDetailResponse)
def get_review_detail(
    version_id: str, db: Session = Depends(get_db)
) -> ReviewDetailResponse:
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Asset version not found.")

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Parent asset not found.")

    brief = db.get(CreativeBrief, asset.brief_id) if asset.brief_id else None
    qc = get_latest_qc_report(db, version.id)
    meta = get_version_metadata(db, version.id)
    reviews = db.scalars(
        select(Review)
        .where(Review.asset_version_id == version.id)
        .order_by(Review.created_at.desc())
    ).all()

    meta_issues = validate_metadata_for_approval(meta)
    block_reasons: list[str] = []
    if version.state != AssetState.NEEDS_REVIEW.value:
        block_reasons.append(f"Version is in '{version.state}' state (must be NEEDS_REVIEW).")
    if qc is None or qc.technical_status != QCStatus.PASSED.value:
        block_reasons.append("Technical QC has not passed.")
    if meta_issues:
        block_reasons.extend(meta_issues)

    brief_summary = None
    if brief is not None:
        palette = brief.color_palette if isinstance(brief.color_palette, list) else []
        brief_summary = CreativeBriefSummary(
            id=brief.id,
            title=brief.title,
            concept=brief.concept,
            visual_style=brief.visual_style,
            color_palette=palette,
            motion_type=brief.motion_type,
            duration_seconds=brief.duration_seconds,
            width=brief.width,
            height=brief.height,
            fps=brief.fps,
            aspect_ratio=brief.aspect_ratio,
            loop_required=brief.loop_required,
            output_format=brief.output_format,
        )

    return ReviewDetailResponse(
        asset_id=asset.id,
        asset_title=asset.title,
        asset_slug=asset.slug,
        asset_category=asset.category,
        asset_state=asset.state,
        version_id=version.id,
        version_number=version.version_number,
        version_state=version.state,
        version_created_at=version.created_at,
        render_params=dict(version.render_params or {}),
        preview_url=build_media_url("preview", version.preview_path),
        rendered_url=build_media_url("rendered", version.rendered_path),
        approved_url=build_media_url("approved", version.approved_path),
        thumbnail_url=build_media_url("thumbnail", version.thumbnail_path),
        rendered_path=version.rendered_path,
        approved_path=version.approved_path,
        brief=brief_summary,
        qc_report=_qc_to_response(qc) if qc else None,
        metadata=_meta_to_response(meta) if meta else None,
        metadata_validation_issues=meta_issues,
        can_approve=len(block_reasons) == 0,
        approval_block_reasons=block_reasons,
        reviews=[_review_to_response(r) for r in reviews],
        version_history=_build_version_history(db, asset.id),
    )


@router.get("/assets/{asset_id}/versions", response_model=list[VersionHistoryItem])
def get_asset_version_history(
    asset_id: str, db: Session = Depends(get_db)
) -> list[VersionHistoryItem]:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    return _build_version_history(db, asset.id)


@router.post("/versions/{version_id}/approve", response_model=ReviewActionResponse)
def approve_asset_version(
    version_id: str, payload: ApproveRequest, db: Session = Depends(get_db)
) -> ReviewActionResponse:
    try:
        review = approve_version(
            db,
            version_id=version_id,
            notes=payload.notes,
            reviewer=payload.reviewer,
            visual_qc_status=payload.visual_qc_status,
        )
    except ReviewError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    version = db.get(AssetVersion, version_id)
    assert version is not None
    return ReviewActionResponse(
        review=_review_to_response(review),
        asset_id=version.asset_id,
        asset_version_id=version.id,
        new_state=version.state,
        approved_path=version.approved_path,
    )


@router.post("/versions/{version_id}/reject", response_model=ReviewActionResponse)
def reject_asset_version(
    version_id: str, payload: RejectRequest, db: Session = Depends(get_db)
) -> ReviewActionResponse:
    try:
        review = reject_version(
            db,
            version_id=version_id,
            reason=payload.reason,
            reviewer=payload.reviewer,
            visual_qc_status=payload.visual_qc_status,
        )
    except ReviewError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    version = db.get(AssetVersion, version_id)
    assert version is not None
    return ReviewActionResponse(
        review=_review_to_response(review),
        asset_id=version.asset_id,
        asset_version_id=version.id,
        new_state=version.state,
        approved_path=version.approved_path,
    )


@router.post(
    "/versions/{version_id}/request-revision", response_model=ReviewActionResponse
)
def request_revision_endpoint(
    version_id: str, payload: RevisionRequest, db: Session = Depends(get_db)
) -> ReviewActionResponse:
    try:
        review = request_revision_for_version(
            db,
            version_id=version_id,
            notes=payload.notes,
            reviewer=payload.reviewer,
            visual_qc_status=payload.visual_qc_status,
        )
    except ReviewError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    version = db.get(AssetVersion, version_id)
    assert version is not None
    return ReviewActionResponse(
        review=_review_to_response(review),
        asset_id=version.asset_id,
        asset_version_id=version.id,
        new_state=version.state,
        approved_path=version.approved_path,
    )


@router.post("/versions/{version_id}/ready-to-upload")
def mark_ready_to_upload_endpoint(
    version_id: str, db: Session = Depends(get_db)
) -> dict[str, str]:
    try:
        version = mark_version_ready_to_upload(db, version_id=version_id)
    except ReviewError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return {
        "asset_id": version.asset_id,
        "asset_version_id": version.id,
        "new_state": version.state,
    }

