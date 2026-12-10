"""REST API router for Asset Library, versioned inspection, and manual-upload ZIP export."""

from datetime import datetime
import json
from pathlib import Path
import zipfile

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT
from app.database import get_db
from app.models import ActivityLog, Asset, AssetMetadata, AssetVersion, QCReport
from app.services.marketplace_service import APPROVED_STATES_FOR_SUBMISSION
from app.services.review_service import build_media_url, get_latest_qc_report, get_version_metadata

router = APIRouter(prefix="/api/assets", tags=["assets"])


class AssetLibraryItem(BaseModel):
    id: str
    title: str
    slug: str
    category: str
    state: str
    current_version_number: int
    version_count: int
    latest_version_id: str | None = None
    latest_version_state: str | None = None
    thumbnail_url: str | None = None
    preview_url: str | None = None
    approved_url: str | None = None
    technical_qc_status: str
    metadata_status: str
    can_export: bool
    created_at: datetime
    updated_at: datetime


class AssetLibraryResponse(BaseModel):
    items: list[AssetLibraryItem]
    total: int
    page: int
    page_size: int


class ExportPackageResponse(BaseModel):
    asset_id: str
    asset_version_id: str
    export_path: str
    download_url: str
    size_bytes: int
    included_files: list[str]


@router.get("", response_model=AssetLibraryResponse)
def list_assets(
    q: str | None = Query(default=None),
    state: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> AssetLibraryResponse:
    stmt = select(Asset)
    if state and state.upper() != "ALL":
        stmt = stmt.where(Asset.state == state.upper())
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Asset.title.ilike(pattern),
                Asset.slug.ilike(pattern),
                Asset.category.ilike(pattern),
            )
        )

    rows = db.scalars(stmt.order_by(Asset.updated_at.desc())).all()
    total = len(rows)
    start = (page - 1) * page_size
    paged = rows[start : start + page_size]

    items: list[AssetLibraryItem] = []
    for asset in paged:
        versions = db.scalars(
            select(AssetVersion)
            .where(AssetVersion.asset_id == asset.id)
            .order_by(AssetVersion.version_number.desc())
        ).all()
        latest = versions[0] if versions else None
        qc = get_latest_qc_report(db, latest.id) if latest else None
        meta = get_version_metadata(db, latest.id) if latest else None
        can_export = bool(
            latest and latest.state in APPROVED_STATES_FOR_SUBMISSION
        )
        items.append(
            AssetLibraryItem(
                id=asset.id,
                title=asset.title,
                slug=asset.slug,
                category=asset.category,
                state=asset.state,
                current_version_number=asset.current_version_number,
                version_count=len(versions),
                latest_version_id=latest.id if latest else None,
                latest_version_state=latest.state if latest else None,
                thumbnail_url=build_media_url("thumbnail", latest.thumbnail_path) if latest else None,
                preview_url=build_media_url("preview", latest.preview_path) if latest else None,
                approved_url=build_media_url("approved", latest.approved_path) if latest else None,
                technical_qc_status=qc.technical_status if qc else "pending",
                metadata_status=meta.status if meta else "missing",
                can_export=can_export,
                created_at=asset.created_at,
                updated_at=asset.updated_at,
            )
        )

    return AssetLibraryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/versions/{version_id}/export", response_model=ExportPackageResponse)
def export_approved_version_package(
    version_id: str, db: Session = Depends(get_db)
) -> ExportPackageResponse:
    """Create a local ZIP export bundle for manual marketplace upload (approved versions only)."""
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Asset version not found.")

    if version.state not in APPROVED_STATES_FOR_SUBMISSION:
        raise HTTPException(
            status_code=409,
            detail=f"Only approved asset versions can be exported (current state: {version.state}).",
        )

    asset = db.get(Asset, version.asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Parent asset not found.")

    media_rel = version.approved_path or version.rendered_path
    if not media_rel:
        raise HTTPException(status_code=404, detail="No rendered or approved video file found.")

    media_file = (PROJECT_ROOT / media_rel).resolve()
    data_root = (PROJECT_ROOT / "data").resolve()
    if data_root not in media_file.parents or not media_file.exists():
        raise HTTPException(status_code=404, detail="Video file not found on disk.")

    meta: AssetMetadata | None = get_version_metadata(db, version.id)
    qc: QCReport | None = get_latest_qc_report(db, version.id)

    exports_dir = (PROJECT_ROOT / "data" / "exports").resolve()
    exports_dir.mkdir(parents=True, exist_ok=True)
    zip_name = f"{asset.slug}_v{version.version_number:03d}_upload_package.zip"
    zip_path = exports_dir / zip_name

    included: list[str] = []
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        video_arcname = f"{asset.slug}_v{version.version_number:03d}.mp4"
        zf.write(media_file, arcname=video_arcname)
        included.append(video_arcname)

        meta_payload = {
            "asset_id": asset.id,
            "asset_version_id": version.id,
            "version_number": version.version_number,
            "title": meta.title if meta else asset.title,
            "description": meta.description if meta else "",
            "keywords": list(meta.keywords or []) if meta else [],
            "marketplace_metadata": dict(meta.marketplace_metadata or {}) if meta else {},
            "technical_qc": {
                "technical_status": qc.technical_status if qc else "unknown",
                "width": qc.width if qc else None,
                "height": qc.height if qc else None,
                "fps": qc.fps if qc else None,
                "duration_seconds": qc.duration_seconds if qc else None,
                "codec": qc.codec if qc else None,
            },
            "manual_upload_notice": "Upload manually to Adobe Stock / Pond5 after reviewing marketplace rules.",
        }
        zf.writestr("metadata.json", json.dumps(meta_payload, indent=2))
        included.append("metadata.json")

        readme_txt = (
            f"Microstock Engine — Manual Upload Package\n"
            f"Asset: {asset.title} (v{version.version_number})\n"
            f"Title: {meta_payload['title']}\n"
            f"Description: {meta_payload['description']}\n"
            f"Keywords: {', '.join(meta_payload['keywords'])}\n"
        )
        zf.writestr("README_UPLOAD.txt", readme_txt)
        included.append("README_UPLOAD.txt")

    rel_export = zip_path.relative_to(PROJECT_ROOT).as_posix()
    db.add(
        ActivityLog(
            entity_type="asset_version",
            entity_id=version.id,
            action="exported",
            summary=f"Exported manual upload package for {asset.title} v{version.version_number}",
            details={"export_path": rel_export, "files": included},
            actor="creative_director",
        )
    )
    db.commit()

    return ExportPackageResponse(
        asset_id=asset.id,
        asset_version_id=version.id,
        export_path=rel_export,
        download_url=f"/api/media/export/{zip_name}",
        size_bytes=zip_path.stat().st_size,
        included_files=included,
    )

