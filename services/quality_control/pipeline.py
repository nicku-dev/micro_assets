"""Database-integrated pipeline for running Technical QC and generating draft metadata."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
API_DIR = PROJECT_ROOT / "apps" / "api"
for p in (str(PROJECT_ROOT), str(API_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.models import (  # noqa: E402
    ActivityLog,
    Asset,
    AssetMetadata,
    AssetVersion,
    CreativeBrief,
    Idea,
    IdeaKeyword,
    Keyword,
    QCReport,
)
from services.metadata import build_metadata_draft  # noqa: E402
from services.quality_control.qc_runner import run_technical_qc  # noqa: E402
from shared.enums import AssetState, MetadataStatus, QCStatus  # noqa: E402


def execute_qc_and_metadata_for_version(
    db: Session,
    version: AssetVersion,
    production_job_id: str | None = None,
    actor: str = "worker",
) -> QCReport:
    """Run Technical QC for an AssetVersion, persist QCReport, transition state, and draft metadata."""
    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise ValueError(f"Asset {version.asset_id} not found for version {version.id}")

    brief = db.get(CreativeBrief, asset.brief_id) if asset.brief_id else None
    idea = db.get(Idea, asset.idea_id) if asset.idea_id else None
    params = dict(version.render_params or {})

    expected_w = params.get("width") or (brief.width if brief else None)
    expected_h = params.get("height") or (brief.height if brief else None)
    expected_fps = params.get("fps") or (brief.fps if brief else None)
    expected_dur = params.get("duration_seconds") or (brief.duration_seconds if brief else None)

    video_path = (
        PROJECT_ROOT / version.rendered_path
        if version.rendered_path
        else PROJECT_ROOT / "data" / "assets" / "rendered" / "_missing.mp4"
    )

    qc_result = run_technical_qc(
        video_path=video_path,
        slug=asset.slug,
        version_number=version.version_number,
        expected_width=int(expected_w) if expected_w else None,
        expected_height=int(expected_h) if expected_h else None,
        expected_fps=float(expected_fps) if expected_fps else None,
        expected_duration=float(expected_dur) if expected_dur else None,
    )

    report = QCReport(
        asset_version_id=version.id,
        production_job_id=production_job_id,
        technical_status=qc_result.technical_status,
        visual_status=qc_result.visual_status,
        file_exists=qc_result.file_exists,
        file_readable=qc_result.file_readable,
        duration_seconds=qc_result.duration_seconds,
        width=qc_result.width,
        height=qc_result.height,
        fps=qc_result.fps,
        codec=qc_result.codec,
        container_format=qc_result.container_format,
        file_size_bytes=qc_result.file_size_bytes,
        has_audio_stream=qc_result.has_audio_stream,
        preview_generated=qc_result.preview_generated,
        checks_detail=qc_result.checks_detail,
        warnings=qc_result.warnings,
        errors=qc_result.errors,
        checked_at=qc_result.checked_at,
    )
    db.add(report)
    db.flush()

    if qc_result.preview_path:
        version.preview_path = qc_result.preview_path
    if qc_result.thumbnail_path:
        version.thumbnail_path = qc_result.thumbnail_path

    if qc_result.technical_status == QCStatus.PASSED.value:
        version.state = AssetState.NEEDS_REVIEW.value
        asset.state = AssetState.NEEDS_REVIEW.value

        # Ensure a draft metadata record exists for this version
        existing_meta = db.scalar(
            select(AssetMetadata).where(AssetMetadata.asset_version_id == version.id)
        )
        if existing_meta is None:
            idea_keywords: list[str] = []
            if idea is not None:
                idea_keywords = list(
                    db.scalars(
                        select(Keyword.term)
                        .join(IdeaKeyword, IdeaKeyword.keyword_id == Keyword.id)
                        .where(IdeaKeyword.idea_id == idea.id)
                    ).all()
                )
            draft = build_metadata_draft(
                asset_title=asset.title,
                niche=idea.niche if idea else None,
                visual_style=brief.visual_style if brief else None,
                motion_type=brief.motion_type if brief else None,
                loop_required=brief.loop_required if brief else True,
                idea_keywords=idea_keywords,
                width=qc_result.width,
                height=qc_result.height,
                fps=qc_result.fps,
                duration_seconds=qc_result.duration_seconds,
                codec=qc_result.codec,
                file_size_bytes=qc_result.file_size_bytes,
            )
            db.add(
                AssetMetadata(
                    asset_version_id=version.id,
                    status=MetadataStatus.DRAFT.value,
                    title=draft.title,
                    description=draft.description,
                    keywords=draft.keywords,
                    marketplace_metadata=draft.marketplace_metadata,
                    technical_properties=draft.technical_properties,
                )
            )

        db.add(
            ActivityLog(
                entity_type="qc_report",
                entity_id=report.id,
                action="passed",
                summary=(
                    f"Technical QC passed for {asset.title} v{version.version_number} "
                    f"({qc_result.width}x{qc_result.height} @ {qc_result.fps}fps) -> NEEDS_REVIEW"
                ),
                details={"asset_version_id": version.id, "preview_generated": qc_result.preview_generated},
                actor=actor,
            )
        )
    else:
        version.state = AssetState.FAILED.value
        asset.state = AssetState.FAILED.value
        db.add(
            ActivityLog(
                entity_type="qc_report",
                entity_id=report.id,
                action="failed",
                summary=f"Technical QC failed for {asset.title} v{version.version_number}",
                details={"errors": qc_result.errors, "asset_version_id": version.id},
                actor=actor,
            )
        )

    db.commit()
    db.refresh(report)
    return report

