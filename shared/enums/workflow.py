"""Shared workflow and domain enums for Microstock Engine."""

from enum import StrEnum


class AssetState(StrEnum):
    """Canonical asset lifecycle state machine."""

    IDEA = "IDEA"
    RESEARCHED = "RESEARCHED"
    SELECTED = "SELECTED"
    BRIEF_READY = "BRIEF_READY"
    QUEUED = "QUEUED"
    GENERATING = "GENERATING"
    QC = "QC"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    READY_TO_UPLOAD = "READY_TO_UPLOAD"
    UPLOADED = "UPLOADED"

    # Additional states
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    ARCHIVED = "ARCHIVED"


class ResearchMethod(StrEnum):
    MANUAL = "manual"
    AI_ASSISTED = "ai_assisted"


class PriorityLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RenderEngine(StrEnum):
    REMOTION = "remotion"
    BLENDER = "blender"
    PYTHON_PROCEDURAL = "python_procedural"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QCStatus(StrEnum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"


class MetadataStatus(StrEnum):
    DRAFT = "draft"
    REVIEWED = "reviewed"
    FINALIZED = "finalized"


class ReviewDecision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    REVISION_REQUIRED = "revision_required"


class MarketplacePlatform(StrEnum):
    ADOBE_STOCK = "adobe_stock"
    POND5 = "pond5"
    OTHER = "other"


class MarketplaceCode(StrEnum):
    ADOBE_STOCK = "ADOBE_STOCK"
    POND5 = "POND5"


class SubmissionStatus(StrEnum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class MarketplaceSubmissionStatus(StrEnum):
    READY = "READY"
    SUBMITTED = "SUBMITTED"
    IN_REVIEW = "IN_REVIEW"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class RejectionCategory(StrEnum):
    TECHNICAL_QUALITY = "TECHNICAL_QUALITY"
    VISUAL_QUALITY = "VISUAL_QUALITY"
    COPYRIGHT_OR_RELEASE = "COPYRIGHT_OR_RELEASE"
    METADATA_OR_KEYWORDS = "METADATA_OR_KEYWORDS"
    COMMERCIAL_OR_CONTENT_POLICY = "COMMERCIAL_OR_CONTENT_POLICY"
    OTHER = "OTHER"


ALLOWED_ASSET_TRANSITIONS: dict[AssetState, set[AssetState]] = {
    AssetState.IDEA: {AssetState.RESEARCHED, AssetState.SELECTED, AssetState.ARCHIVED},
    AssetState.RESEARCHED: {AssetState.SELECTED, AssetState.REJECTED, AssetState.ARCHIVED},
    AssetState.SELECTED: {AssetState.BRIEF_READY, AssetState.ARCHIVED},
    AssetState.BRIEF_READY: {AssetState.QUEUED, AssetState.ARCHIVED},
    AssetState.QUEUED: {AssetState.GENERATING, AssetState.FAILED, AssetState.ARCHIVED},
    AssetState.GENERATING: {AssetState.QC, AssetState.FAILED},
    AssetState.QC: {AssetState.NEEDS_REVIEW, AssetState.FAILED},
    AssetState.NEEDS_REVIEW: {
        AssetState.APPROVED,
        AssetState.REJECTED,
        AssetState.REVISION_REQUIRED,
    },
    AssetState.APPROVED: {AssetState.READY_TO_UPLOAD, AssetState.ARCHIVED},
    AssetState.READY_TO_UPLOAD: {AssetState.UPLOADED, AssetState.ARCHIVED},
    AssetState.UPLOADED: {AssetState.ARCHIVED},
    AssetState.FAILED: {AssetState.QUEUED, AssetState.REVISION_REQUIRED, AssetState.ARCHIVED},
    AssetState.REVISION_REQUIRED: {AssetState.BRIEF_READY, AssetState.QUEUED, AssetState.ARCHIVED},
    AssetState.REJECTED: {AssetState.REVISION_REQUIRED, AssetState.ARCHIVED},
    AssetState.ARCHIVED: set(),
}


def can_transition(current: AssetState, target: AssetState) -> bool:
    """Return True if transitioning from current state to target state is allowed."""
    return target in ALLOWED_ASSET_TRANSITIONS.get(current, set())

