"""Server-side Review Center & Human Approval Workflow service layer.

Enforces all 12 Approval Business Rules transactionally on the server:
1. Only the exact asset_version being reviewed can be approved/rejected/revised.
2. Technical QC must be `passed`.
3. Metadata must pass basic application validation.
4. Approval creates an immutable Review record.
5. Approval records UTC timestamp and decision.
6. Approval transitions asset_version (and asset) state cleanly.
7. Newly rendered versions never inherit an older version's approval.
8. Reject requires a non-empty reason.
9. Request Revision requires a non-empty revision note.
10. Rejected versions cannot become READY_TO_UPLOAD.
11. Only APPROVED versions can become READY_TO_UPLOAD.
12. All decisions are auditable via reviews + activity_logs.
"""

from datetime import datetime, timezone
from pathlib import Path
import shutil
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT
from app.models import (
    ActivityLog,
    Asset,
    AssetMetadata,
    AssetVersion,
    QCReport,
    Review,
)
from shared.enums import AssetState, MetadataStatus, QCStatus, ReviewDecision


class ReviewError(Exception):
    """Base domain error for review workflow violations."""

    status_code: int = 400

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class ReviewNotFoundError(ReviewError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=404)


class ReviewConflictError(ReviewError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=409)


class ReviewValidationError(ReviewError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=422)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_latest_qc_report(db: Session, version_id: str) -> QCReport | None:
    return db.scalar(
        select(QCReport)
        .where(QCReport.asset_version_id == version_id)
        .order_by(QCReport.created_at.desc())
        .limit(1)
    )


def get_version_metadata(db: Session, version_id: str) -> AssetMetadata | None:
    return db.scalar(
        select(AssetMetadata).where(AssetMetadata.asset_version_id == version_id)
    )


def validate_metadata_for_approval(meta: AssetMetadata | None) -> list[str]:
    """Return list of basic application validation warnings/errors for metadata."""
    issues: list[str] = []
    if meta is None:
        return ["Metadata draft is missing for this version."]

    if not meta.title or not meta.title.strip():
        issues.append("Title must not be empty.")
    if not meta.description or not meta.description.strip():
        issues.append("Description must not be empty.")

    keywords = meta.keywords if isinstance(meta.keywords, list) else None
    if not keywords or len([k for k in keywords if isinstance(k, str) and k.strip()]) == 0:
        issues.append("At least one keyword is required.")
    else:
        cleaned = [k.strip().lower() for k in keywords if isinstance(k, str) and k.strip()]
        if len(cleaned) != len(set(cleaned)):
            issues.append("Duplicate keywords detected; please deduplicate before approval.")

    if meta.marketplace_metadata is not None and not isinstance(meta.marketplace_metadata, dict):
        issues.append("Invalid marketplace metadata structure (expected JSON object).")

    return issues


def _copy_to_approved_storage(asset: Asset, version: AssetVersion) -> str | None:
    """Copy rendered MP4 into data/assets/approved/ without modifying or deleting source/rendered files."""
    if not version.rendered_path:
        return None
    src = (PROJECT_ROOT / version.rendered_path).resolve()
    data_root = (PROJECT_ROOT / "data").resolve()
    if data_root not in src.parents or not src.exists() or not src.is_file():
        return None

    approved_dir = (PROJECT_ROOT / "data" / "assets" / "approved").resolve()
    approved_dir.mkdir(parents=True, exist_ok=True)
    dest = approved_dir / f"{asset.slug}_v{version.version_number:03d}_approved.mp4"
    shutil.copy2(src, dest)
    return dest.relative_to(PROJECT_ROOT).as_posix()


def approve_version(
    db: Session,
    *,
    version_id: str,
    notes: str | None = None,
    reviewer: str = "creative_director",
    visual_qc_status: str | None = None,
) -> Review:
    """Approve an exact AssetVersion after enforcing all technical QC & metadata rules."""
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise ReviewNotFoundError("Asset version not found.")

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise ReviewNotFoundError("Parent asset not found.")

    if version.state != AssetState.NEEDS_REVIEW.value:
        raise ReviewConflictError(
            f"Only versions in NEEDS_REVIEW state can be approved (current state: {version.state})."
        )

    latest_qc = get_latest_qc_report(db, version.id)
    if latest_qc is None or latest_qc.technical_status != QCStatus.PASSED.value:
        raise ReviewConflictError(
            "Approval blocked: Technical QC must pass before a version can be approved."
        )

    meta = get_version_metadata(db, version.id)
    meta_issues = validate_metadata_for_approval(meta)
    if meta_issues:
        raise ReviewValidationError(
            "Approval blocked: Metadata validation failed — " + " ".join(meta_issues)
        )

    # Optional explicit human Visual QC status (never auto-passed)
    if visual_qc_status is not None:
        if visual_qc_status not in {"not_checked", "passed", "failed"}:
            raise ReviewValidationError("Invalid visual_qc_status value.")
        latest_qc.visual_status = visual_qc_status

    now = _utc_now()
    review = Review(
        asset_version_id=version.id,
        qc_report_id=latest_qc.id,
        decision=ReviewDecision.APPROVED.value,
        notes=notes.strip() if notes and notes.strip() else None,
        reviewer=reviewer,
        reviewed_at=now,
    )
    db.add(review)

    # Copy rendered file to approved storage without touching rendered/source files
    approved_rel = _copy_to_approved_storage(asset, version)
    if approved_rel:
        version.approved_path = approved_rel

    version.state = AssetState.APPROVED.value
    asset.state = AssetState.APPROVED.value

    if meta is not None and meta.status == MetadataStatus.DRAFT.value:
        meta.status = MetadataStatus.REVIEWED.value

    db.add(
        ActivityLog(
            entity_type="review",
            entity_id=review.id,
            action="approved",
            summary=f"Approved {asset.title} v{version.version_number}",
            details={
                "asset_id": asset.id,
                "asset_version_id": version.id,
                "version_number": version.version_number,
                "qc_report_id": latest_qc.id,
                "approved_path": version.approved_path,
            },
            actor=reviewer,
        )
    )
    db.commit()
    db.refresh(review)
    return review


def reject_version(
    db: Session,
    *,
    version_id: str,
    reason: str,
    reviewer: str = "creative_director",
    visual_qc_status: str | None = None,
) -> Review:
    """Reject an exact AssetVersion. Requires a non-empty rejection reason."""
    cleaned_reason = (reason or "").strip()
    if len(cleaned_reason) < 3:
        raise ReviewValidationError("Rejection requires a clear reason (at least 3 characters).")

    version = db.get(AssetVersion, version_id)
    if version is None:
        raise ReviewNotFoundError("Asset version not found.")

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise ReviewNotFoundError("Parent asset not found.")

    if version.state != AssetState.NEEDS_REVIEW.value:
        raise ReviewConflictError(
            f"Only versions in NEEDS_REVIEW state can be rejected (current state: {version.state})."
        )

    latest_qc = get_latest_qc_report(db, version.id)
    if visual_qc_status in {"not_checked", "passed", "failed"} and latest_qc is not None:
        latest_qc.visual_status = visual_qc_status

    now = _utc_now()
    review = Review(
        asset_version_id=version.id,
        qc_report_id=latest_qc.id if latest_qc else None,
        decision=ReviewDecision.REJECTED.value,
        notes=cleaned_reason,
        reviewer=reviewer,
        reviewed_at=now,
    )
    db.add(review)

    version.state = AssetState.REJECTED.value
    asset.state = AssetState.REJECTED.value

    db.add(
        ActivityLog(
            entity_type="review",
            entity_id=review.id,
            action="rejected",
            summary=f"Rejected {asset.title} v{version.version_number}: {cleaned_reason[:120]}",
            details={
                "asset_id": asset.id,
                "asset_version_id": version.id,
                "version_number": version.version_number,
                "reason": cleaned_reason,
            },
            actor=reviewer,
        )
    )
    db.commit()
    db.refresh(review)
    return review


def request_revision_for_version(
    db: Session,
    *,
    version_id: str,
    notes: str,
    reviewer: str = "creative_director",
    visual_qc_status: str | None = None,
) -> Review:
    """Request revision for an exact AssetVersion. Requires a non-empty revision note."""
    cleaned_notes = (notes or "").strip()
    if len(cleaned_notes) < 3:
        raise ReviewValidationError(
            "Requesting a revision requires a revision note (at least 3 characters)."
        )

    version = db.get(AssetVersion, version_id)
    if version is None:
        raise ReviewNotFoundError("Asset version not found.")

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise ReviewNotFoundError("Parent asset not found.")

    if version.state != AssetState.NEEDS_REVIEW.value:
        raise ReviewConflictError(
            f"Only versions in NEEDS_REVIEW state can request revision (current state: {version.state})."
        )

    latest_qc = get_latest_qc_report(db, version.id)
    if visual_qc_status in {"not_checked", "passed", "failed"} and latest_qc is not None:
        latest_qc.visual_status = visual_qc_status

    now = _utc_now()
    review = Review(
        asset_version_id=version.id,
        qc_report_id=latest_qc.id if latest_qc else None,
        decision=ReviewDecision.REVISION_REQUIRED.value,
        notes=cleaned_notes,
        reviewer=reviewer,
        reviewed_at=now,
    )
    db.add(review)

    version.state = AssetState.REVISION_REQUIRED.value
    asset.state = AssetState.REVISION_REQUIRED.value

    db.add(
        ActivityLog(
            entity_type="review",
            entity_id=review.id,
            action="revision_required",
            summary=f"Requested revision for {asset.title} v{version.version_number}: {cleaned_notes[:120]}",
            details={
                "asset_id": asset.id,
                "asset_version_id": version.id,
                "version_number": version.version_number,
                "notes": cleaned_notes,
            },
            actor=reviewer,
        )
    )
    db.commit()
    db.refresh(review)
    return review


def mark_version_ready_to_upload(
    db: Session,
    *,
    version_id: str,
    actor: str = "creative_director",
) -> AssetVersion:
    """Transition an APPROVED version to READY_TO_UPLOAD. Rejected/unapproved versions are blocked."""
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise ReviewNotFoundError("Asset version not found.")

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise ReviewNotFoundError("Parent asset not found.")

    if version.state != AssetState.APPROVED.value:
        raise ReviewConflictError(
            f"Only APPROVED versions can become READY_TO_UPLOAD (current state: {version.state})."
        )

    version.state = AssetState.READY_TO_UPLOAD.value
    asset.state = AssetState.READY_TO_UPLOAD.value

    db.add(
        ActivityLog(
            entity_type="asset_version",
            entity_id=version.id,
            action="ready_to_upload",
            summary=f"Marked {asset.title} v{version.version_number} as READY_TO_UPLOAD",
            details={"asset_id": asset.id, "version_number": version.version_number},
            actor=actor,
        )
    )
    db.commit()
    db.refresh(version)
    return version


def build_media_url(kind: str, rel_path: str | None) -> str | None:
    if not rel_path:
        return None
    return f"/api/media/{kind}/{Path(rel_path).name}"

