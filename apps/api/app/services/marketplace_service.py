"""Server-side Marketplace Operations & Performance Tracking service layer (Phase 7).

Enforces all 12 business rules transactionally:
1. Only an approved asset version (APPROVED / READY_TO_UPLOAD / UPLOADED) can be submitted.
2. Submission references exact approved asset_version_id and asset_id.
3. Independent Adobe Stock and Pond5 submissions per asset version; blocks duplicate active submissions.
4. Rejected submission requires non-empty rejection_reason and valid rejection_category.
5. Accepted submissions cannot be silently converted to rejected.
6. All status changes and category updates are recorded in activity_logs.
7. Performance records must reference an existing submission.
8. Historical performance records are preserved; duplicate (submission_id, reporting_period) blocked on POST.
9. Revenue retains its currency; analytics never merge different currencies.
10. New asset versions never inherit old submission or approval status.
11. Status changes on one marketplace never alter another marketplace's submission.
12. Manual data entry is explicitly distinguished from verified marketplace data.
"""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ActivityLog,
    Asset,
    AssetVersion,
    MarketplaceAccount,
    SalesRecord,
    UploadRecord,
)
from shared.enums import (
    AssetState,
    MarketplaceCode,
    MarketplacePlatform,
    MarketplaceSubmissionStatus,
    RejectionCategory,
)

MANUAL_DATA_DISCLAIMER = (
    "All submission statuses, downloads, and revenue figures are manually entered "
    "local records and are NOT verified or synced from Adobe Stock or Pond5."
)

APPROVED_STATES_FOR_SUBMISSION = {
    AssetState.APPROVED.value,
    AssetState.READY_TO_UPLOAD.value,
    AssetState.UPLOADED.value,
}

ACTIVE_SUBMISSION_STATUSES = {
    MarketplaceSubmissionStatus.READY.value,
    MarketplaceSubmissionStatus.SUBMITTED.value,
    MarketplaceSubmissionStatus.IN_REVIEW.value,
    MarketplaceSubmissionStatus.ACCEPTED.value,
}

ALLOWED_SUBMISSION_TRANSITIONS: dict[str, set[str]] = {
    MarketplaceSubmissionStatus.READY.value: {
        MarketplaceSubmissionStatus.SUBMITTED.value,
        MarketplaceSubmissionStatus.WITHDRAWN.value,
    },
    MarketplaceSubmissionStatus.SUBMITTED.value: {
        MarketplaceSubmissionStatus.IN_REVIEW.value,
        MarketplaceSubmissionStatus.ACCEPTED.value,
        MarketplaceSubmissionStatus.REJECTED.value,
        MarketplaceSubmissionStatus.WITHDRAWN.value,
    },
    MarketplaceSubmissionStatus.IN_REVIEW.value: {
        MarketplaceSubmissionStatus.ACCEPTED.value,
        MarketplaceSubmissionStatus.REJECTED.value,
        MarketplaceSubmissionStatus.WITHDRAWN.value,
    },
    MarketplaceSubmissionStatus.ACCEPTED.value: {
        MarketplaceSubmissionStatus.WITHDRAWN.value,
    },
    MarketplaceSubmissionStatus.REJECTED.value: {
        MarketplaceSubmissionStatus.WITHDRAWN.value,
    },
    MarketplaceSubmissionStatus.WITHDRAWN.value: set(),
}


class MarketplaceError(Exception):
    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class MarketplaceNotFoundError(MarketplaceError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=404)


class MarketplaceConflictError(MarketplaceError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=409)


class MarketplaceValidationError(MarketplaceError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=422)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _get_or_create_marketplace_account(
    db: Session, marketplace: MarketplaceCode
) -> MarketplaceAccount:
    platform = (
        MarketplacePlatform.ADOBE_STOCK.value
        if marketplace == MarketplaceCode.ADOBE_STOCK
        else MarketplacePlatform.POND5.value
    )
    account = db.scalar(
        select(MarketplaceAccount).where(MarketplaceAccount.platform == platform).limit(1)
    )
    if account is not None:
        return account

    label = "Adobe Stock (Manual)" if marketplace == MarketplaceCode.ADOBE_STOCK else "Pond5 (Manual)"
    account = MarketplaceAccount(
        platform=platform,
        account_name=label,
        is_active=True,
        notes="Local manual tracking account (no automated upload).",
    )
    db.add(account)
    db.flush()
    return account


def create_submission(
    db: Session,
    *,
    asset_version_id: str,
    marketplace: MarketplaceCode,
    marketplace_item_id: str | None = None,
    notes: str | None = None,
    actor: str = "creative_director",
) -> UploadRecord:
    version = db.get(AssetVersion, asset_version_id)
    if version is None:
        raise MarketplaceNotFoundError("Asset version not found.")

    if version.state not in APPROVED_STATES_FOR_SUBMISSION:
        raise MarketplaceConflictError(
            f"Only approved asset versions can be submitted to marketplaces (current state: {version.state})."
        )

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise MarketplaceNotFoundError("Parent asset not found.")

    # Prevent duplicate active submission for same (asset_version_id, marketplace)
    existing_active = db.scalar(
        select(UploadRecord).where(
            UploadRecord.asset_version_id == version.id,
            UploadRecord.marketplace == marketplace.value,
            UploadRecord.submission_status.in_(ACTIVE_SUBMISSION_STATUSES),
        )
    )
    if existing_active is not None:
        raise MarketplaceConflictError(
            f"An active {marketplace.value} submission ({existing_active.id}) already exists for "
            f"{asset.title} v{version.version_number}."
        )

    account = _get_or_create_marketplace_account(db, marketplace)

    record = UploadRecord(
        asset_id=asset.id,
        asset_version_id=version.id,
        marketplace_account_id=account.id,
        marketplace=marketplace.value,
        submission_status=MarketplaceSubmissionStatus.READY.value,
        external_reference=marketplace_item_id.strip() if marketplace_item_id and marketplace_item_id.strip() else None,
        notes=notes.strip() if notes and notes.strip() else None,
    )
    db.add(record)
    db.flush()

    db.add(
        ActivityLog(
            entity_type="marketplace_submission",
            entity_id=record.id,
            action="created",
            summary=f"Created {marketplace.value} submission (READY) for {asset.title} v{version.version_number}",
            details={
                "asset_id": asset.id,
                "asset_version_id": version.id,
                "marketplace": marketplace.value,
                "status": record.submission_status,
            },
            actor=actor,
        )
    )
    db.commit()
    db.refresh(record)
    return record


def update_submission(
    db: Session,
    *,
    submission_id: str,
    submission_status: MarketplaceSubmissionStatus | None = None,
    marketplace_item_id: str | None = None,
    rejection_category: RejectionCategory | None = None,
    notes: str | None = None,
    actor: str = "creative_director",
) -> UploadRecord:
    record = db.get(UploadRecord, submission_id)
    if record is None:
        raise MarketplaceNotFoundError("Marketplace submission not found.")

    changes: dict[str, str | None] = {}

    if submission_status is not None and submission_status.value != record.submission_status:
        allowed = ALLOWED_SUBMISSION_TRANSITIONS.get(record.submission_status, set())
        if submission_status.value not in allowed:
            raise MarketplaceConflictError(
                f"Invalid submission status transition: {record.submission_status} -> {submission_status.value}."
            )
        if submission_status == MarketplaceSubmissionStatus.REJECTED:
            raise MarketplaceValidationError(
                "Use the dedicated /reject endpoint with a mandatory rejection reason."
            )
        old_status = record.submission_status
        record.submission_status = submission_status.value
        now = _utc_now()
        if submission_status == MarketplaceSubmissionStatus.SUBMITTED and record.uploaded_at is None:
            record.uploaded_at = now
        elif submission_status == MarketplaceSubmissionStatus.IN_REVIEW:
            record.review_date = now
        elif submission_status == MarketplaceSubmissionStatus.ACCEPTED:
            record.acceptance_date = now
            record.decision_at = now
        changes["status"] = f"{old_status} -> {record.submission_status}"

    if marketplace_item_id is not None:
        record.external_reference = marketplace_item_id.strip() or None
        changes["marketplace_item_id"] = record.external_reference

    if rejection_category is not None:
        if record.submission_status != MarketplaceSubmissionStatus.REJECTED.value:
            raise MarketplaceConflictError(
                "Rejection category can only be updated on REJECTED submissions."
            )
        record.rejection_category = rejection_category.value
        changes["rejection_category"] = rejection_category.value

    if notes is not None:
        record.notes = notes.strip() or None
        changes["notes"] = "updated"

    if changes:
        db.add(
            ActivityLog(
                entity_type="marketplace_submission",
                entity_id=record.id,
                action="updated",
                summary=f"Updated {record.marketplace} submission {record.id[:8]} ({', '.join(changes.keys())})",
                details=changes,
                actor=actor,
            )
        )
        db.commit()
        db.refresh(record)

    return record


def mark_submission_submitted(
    db: Session,
    *,
    submission_id: str,
    marketplace_item_id: str | None = None,
    submission_date: datetime | None = None,
    notes: str | None = None,
    actor: str = "creative_director",
) -> UploadRecord:
    record = db.get(UploadRecord, submission_id)
    if record is None:
        raise MarketplaceNotFoundError("Marketplace submission not found.")

    if MarketplaceSubmissionStatus.SUBMITTED.value not in ALLOWED_SUBMISSION_TRANSITIONS.get(
        record.submission_status, set()
    ):
        raise MarketplaceConflictError(
            f"Cannot mark submission as SUBMITTED from status '{record.submission_status}'."
        )

    record.submission_status = MarketplaceSubmissionStatus.SUBMITTED.value
    record.uploaded_at = submission_date or _utc_now()
    if marketplace_item_id is not None:
        record.external_reference = marketplace_item_id.strip() or None
    if notes is not None and notes.strip():
        record.notes = notes.strip()

    db.add(
        ActivityLog(
            entity_type="marketplace_submission",
            entity_id=record.id,
            action="submitted",
            summary=f"Marked {record.marketplace} submission as SUBMITTED (manual upload)",
            details={
                "asset_version_id": record.asset_version_id,
                "marketplace": record.marketplace,
                "marketplace_item_id": record.external_reference,
            },
            actor=actor,
        )
    )
    db.commit()
    db.refresh(record)
    return record


def mark_submission_accepted(
    db: Session,
    *,
    submission_id: str,
    marketplace_item_id: str | None = None,
    acceptance_date: datetime | None = None,
    notes: str | None = None,
    actor: str = "creative_director",
) -> UploadRecord:
    record = db.get(UploadRecord, submission_id)
    if record is None:
        raise MarketplaceNotFoundError("Marketplace submission not found.")

    if MarketplaceSubmissionStatus.ACCEPTED.value not in ALLOWED_SUBMISSION_TRANSITIONS.get(
        record.submission_status, set()
    ):
        raise MarketplaceConflictError(
            f"Cannot accept submission from status '{record.submission_status}'."
        )

    now = acceptance_date or _utc_now()
    record.submission_status = MarketplaceSubmissionStatus.ACCEPTED.value
    record.acceptance_date = now
    record.decision_at = now
    if marketplace_item_id is not None:
        record.external_reference = marketplace_item_id.strip() or None
    if notes is not None and notes.strip():
        record.notes = notes.strip()

    db.add(
        ActivityLog(
            entity_type="marketplace_submission",
            entity_id=record.id,
            action="accepted",
            summary=f"Recorded {record.marketplace} submission ACCEPTED",
            details={
                "asset_version_id": record.asset_version_id,
                "marketplace": record.marketplace,
                "marketplace_item_id": record.external_reference,
            },
            actor=actor,
        )
    )
    db.commit()
    db.refresh(record)
    return record


def mark_submission_rejected(
    db: Session,
    *,
    submission_id: str,
    rejection_reason: str,
    rejection_category: RejectionCategory = RejectionCategory.OTHER,
    notes: str | None = None,
    actor: str = "creative_director",
) -> UploadRecord:
    cleaned_reason = (rejection_reason or "").strip()
    if len(cleaned_reason) < 3:
        raise MarketplaceValidationError(
            "Rejecting a submission requires a clear rejection reason (at least 3 characters)."
        )

    record = db.get(UploadRecord, submission_id)
    if record is None:
        raise MarketplaceNotFoundError("Marketplace submission not found.")

    if MarketplaceSubmissionStatus.REJECTED.value not in ALLOWED_SUBMISSION_TRANSITIONS.get(
        record.submission_status, set()
    ):
        raise MarketplaceConflictError(
            f"Cannot reject submission from status '{record.submission_status}'. "
            "Accepted submissions cannot be silently converted to rejected."
        )

    now = _utc_now()
    record.submission_status = MarketplaceSubmissionStatus.REJECTED.value
    record.rejection_reason = cleaned_reason
    record.rejection_category = rejection_category.value
    record.decision_at = now
    if notes is not None and notes.strip():
        record.notes = notes.strip()

    db.add(
        ActivityLog(
            entity_type="marketplace_submission",
            entity_id=record.id,
            action="rejected",
            summary=f"Recorded {record.marketplace} submission REJECTED ({rejection_category.value})",
            details={
                "asset_version_id": record.asset_version_id,
                "marketplace": record.marketplace,
                "rejection_category": rejection_category.value,
                "rejection_reason": cleaned_reason,
            },
            actor=actor,
        )
    )
    db.commit()
    db.refresh(record)
    return record


# ==================== PERFORMANCE RECORDS ====================


def create_performance_record(
    db: Session,
    *,
    submission_id: str,
    reporting_period: str,
    downloads: int,
    revenue: Decimal,
    currency: str = "USD",
    notes: str | None = None,
    recorded_at: datetime | None = None,
    actor: str = "creative_director",
) -> SalesRecord:
    submission = db.get(UploadRecord, submission_id)
    if submission is None:
        raise MarketplaceNotFoundError("Marketplace submission not found.")

    period = reporting_period.strip()
    if len(period) < 4:
        raise MarketplaceValidationError("Reporting period must be at least 4 characters (e.g. 2026-12).")

    curr = currency.strip().upper()
    if len(curr) != 3 or not curr.isalpha():
        raise MarketplaceValidationError("Currency must be a 3-letter ISO code (e.g. USD, EUR).")

    # Prevent duplicate active reporting-period record for same submission
    existing = db.scalar(
        select(SalesRecord).where(
            SalesRecord.upload_record_id == submission.id,
            SalesRecord.reporting_period == period,
            SalesRecord.is_deleted.is_(False),
        )
    )
    if existing is not None:
        raise MarketplaceConflictError(
            f"Performance record already exists for submission {submission.id[:8]} in period '{period}'. "
            "Use explicit update (PATCH) to edit it."
        )

    rec = SalesRecord(
        upload_record_id=submission.id,
        asset_id=submission.asset_id,
        asset_version_id=submission.asset_version_id,
        marketplace_account_id=submission.marketplace_account_id,
        marketplace=submission.marketplace,
        reporting_period=period,
        sale_date=recorded_at or _utc_now(),
        units=downloads,
        gross_revenue=revenue,
        net_revenue=revenue,
        currency=curr,
        source="manual",
        is_deleted=False,
        notes=notes.strip() if notes and notes.strip() else None,
    )
    db.add(rec)
    db.flush()

    db.add(
        ActivityLog(
            entity_type="marketplace_performance",
            entity_id=rec.id,
            action="recorded",
            summary=(
                f"Recorded manual performance for {submission.marketplace} ({period}): "
                f"{downloads} downloads, {revenue} {curr}"
            ),
            details={
                "submission_id": submission.id,
                "reporting_period": period,
                "downloads": downloads,
                "revenue": str(revenue),
                "currency": curr,
                "source": "manual",
            },
            actor=actor,
        )
    )
    db.commit()
    db.refresh(rec)
    return rec


def update_performance_record(
    db: Session,
    *,
    record_id: str,
    downloads: int | None = None,
    revenue: Decimal | None = None,
    currency: str | None = None,
    notes: str | None = None,
    actor: str = "creative_director",
) -> SalesRecord:
    rec = db.get(SalesRecord, record_id)
    if rec is None or rec.is_deleted:
        raise MarketplaceNotFoundError("Performance record not found.")

    if downloads is not None:
        rec.units = downloads
    if revenue is not None:
        rec.gross_revenue = revenue
        rec.net_revenue = revenue
    if currency is not None:
        curr = currency.strip().upper()
        if len(curr) != 3 or not curr.isalpha():
            raise MarketplaceValidationError("Currency must be a 3-letter ISO code.")
        rec.currency = curr
    if notes is not None:
        rec.notes = notes.strip() or None

    db.add(
        ActivityLog(
            entity_type="marketplace_performance",
            entity_id=rec.id,
            action="updated",
            summary=(
                f"Updated manual performance ({rec.reporting_period}): "
                f"{rec.units} downloads, {rec.net_revenue} {rec.currency}"
            ),
            details={
                "downloads": rec.units,
                "revenue": str(rec.net_revenue),
                "currency": rec.currency,
            },
            actor=actor,
        )
    )
    db.commit()
    db.refresh(rec)
    return rec


def soft_delete_performance_record(
    db: Session,
    *,
    record_id: str,
    actor: str = "creative_director",
) -> SalesRecord:
    rec = db.get(SalesRecord, record_id)
    if rec is None or rec.is_deleted:
        raise MarketplaceNotFoundError("Performance record not found.")

    rec.is_deleted = True
    db.add(
        ActivityLog(
            entity_type="marketplace_performance",
            entity_id=rec.id,
            action="soft_deleted",
            summary=f"Soft-deleted manual performance record ({rec.reporting_period})",
            details={"submission_id": rec.upload_record_id, "reporting_period": rec.reporting_period},
            actor=actor,
        )
    )
    db.commit()
    db.refresh(rec)
    return rec

