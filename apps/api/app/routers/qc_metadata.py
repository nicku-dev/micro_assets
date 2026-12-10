"""REST API router for Technical QC, Metadata Studio, and safe local media streaming."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT
from app.database import get_db
from app.models import ActivityLog, AssetMetadata, AssetVersion, QCReport
from app.schemas.qc_metadata import (
    MetadataResponse,
    MetadataUpdate,
    QCReportResponse,
)
from services.quality_control.pipeline import execute_qc_and_metadata_for_version

router = APIRouter(prefix="/api", tags=["qc-metadata"])

MEDIA_DIRS: dict[str, Path] = {
    "rendered": PROJECT_ROOT / "data" / "assets" / "rendered",
    "preview": PROJECT_ROOT / "data" / "assets" / "preview",
    "approved": PROJECT_ROOT / "data" / "assets" / "approved",
    "thumbnail": PROJECT_ROOT / "data" / "thumbnails",
    "export": PROJECT_ROOT / "data" / "exports",
}


def _qc_to_response(report: QCReport) -> QCReportResponse:
    return QCReportResponse(
        id=report.id,
        asset_version_id=report.asset_version_id,
        production_job_id=report.production_job_id,
        technical_status=report.technical_status,
        visual_status=report.visual_status,
        file_exists=report.file_exists,
        file_readable=report.file_readable,
        duration_seconds=report.duration_seconds,
        width=report.width,
        height=report.height,
        fps=report.fps,
        codec=report.codec,
        container_format=report.container_format,
        file_size_bytes=report.file_size_bytes,
        has_audio_stream=report.has_audio_stream,
        preview_generated=report.preview_generated,
        checks_detail=dict(report.checks_detail or {}),
        warnings=list(report.warnings or []),
        errors=list(report.errors or []),
        checked_at=report.checked_at,
        created_at=report.created_at,
    )


def _meta_to_response(meta: AssetMetadata) -> MetadataResponse:
    return MetadataResponse(
        id=meta.id,
        asset_version_id=meta.asset_version_id,
        status=meta.status,
        title=meta.title,
        description=meta.description,
        keywords=list(meta.keywords or []),
        marketplace_metadata=dict(meta.marketplace_metadata or {}),
        technical_properties=dict(meta.technical_properties or {}),
        created_at=meta.created_at,
        updated_at=meta.updated_at,
    )


# ==================== QUALITY CONTROL ====================


@router.get("/qc/reports", response_model=list[QCReportResponse])
def list_qc_reports(
    asset_version_id: str | None = Query(default=None),
    technical_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[QCReportResponse]:
    stmt = select(QCReport)
    if asset_version_id:
        stmt = stmt.where(QCReport.asset_version_id == asset_version_id)
    if technical_status:
        stmt = stmt.where(QCReport.technical_status == technical_status)
    rows = db.scalars(stmt.order_by(QCReport.created_at.desc()).limit(limit)).all()
    return [_qc_to_response(r) for r in rows]


@router.post("/qc/versions/{version_id}/run", response_model=QCReportResponse)
def run_qc_for_version(
    version_id: str, db: Session = Depends(get_db)
) -> QCReportResponse:
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Asset version not found")
    report = execute_qc_and_metadata_for_version(
        db=db, version=version, actor="creative_director"
    )
    return _qc_to_response(report)


# ==================== METADATA STUDIO ====================


@router.get("/metadata/versions/{version_id}", response_model=MetadataResponse)
def get_version_metadata(
    version_id: str, db: Session = Depends(get_db)
) -> MetadataResponse:
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Asset version not found")

    meta = db.scalar(
        select(AssetMetadata).where(AssetMetadata.asset_version_id == version.id)
    )
    if meta is None:
        raise HTTPException(
            status_code=404,
            detail="Metadata draft not generated yet. Run Technical QC first.",
        )
    return _meta_to_response(meta)


@router.patch("/metadata/versions/{version_id}", response_model=MetadataResponse)
def update_version_metadata(
    version_id: str, payload: MetadataUpdate, db: Session = Depends(get_db)
) -> MetadataResponse:
    meta = db.scalar(
        select(AssetMetadata).where(AssetMetadata.asset_version_id == version_id)
    )
    if meta is None:
        raise HTTPException(status_code=404, detail="Metadata record not found")

    if payload.title is not None:
        meta.title = payload.title.strip()
    if payload.description is not None:
        meta.description = payload.description.strip() or None
    if payload.keywords is not None:
        meta.keywords = list(
            dict.fromkeys(k.strip().lower() for k in payload.keywords if k and k.strip())
        )
    if payload.marketplace_metadata is not None:
        meta.marketplace_metadata = payload.marketplace_metadata
    if payload.status is not None:
        meta.status = payload.status.value

    db.add(
        ActivityLog(
            entity_type="metadata",
            entity_id=meta.id,
            action="updated",
            summary=f"Updated metadata draft '{meta.title}' (status: {meta.status})",
            details={"asset_version_id": version_id, "status": meta.status},
            actor="creative_director",
        )
    )
    db.commit()
    db.refresh(meta)
    return _meta_to_response(meta)


# ==================== SAFE LOCAL MEDIA STREAMING ====================


@router.get("/media/{kind}/{filename}")
def serve_local_media(kind: str, filename: str) -> FileResponse:
    base_dir = MEDIA_DIRS.get(kind)
    if base_dir is None:
        raise HTTPException(status_code=404, detail="Unsupported media kind")

    # Prevent path traversal strictly
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    resolved_base = base_dir.resolve()
    target = (resolved_base / filename).resolve()
    if resolved_base not in target.parents or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Media file not found")

    if kind == "thumbnail":
        media_type = "image/jpeg"
    elif kind == "export":
        media_type = "application/zip"
    else:
        media_type = "video/mp4"
    return FileResponse(path=str(target), media_type=media_type, filename=filename)

