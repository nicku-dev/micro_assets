"""REST API router for Template Library and Production Queue (Phase 4)."""

from datetime import datetime, timezone
from pathlib import Path
import re

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT
from app.database import SessionLocal, get_db
from app.models import (
    ActivityLog,
    Asset,
    AssetVersion,
    CreativeBrief,
    ProductionJob,
    Template,
)
from app.schemas.production import (
    JobLogResponse,
    ProductionJobCreate,
    ProductionJobListResponse,
    ProductionJobResponse,
    TemplateCreate,
    TemplateResponse,
    TemplateUpdate,
)
from services.worker import trigger_worker_in_background
from shared.enums import AssetState, JobStatus, RenderEngine

router = APIRouter(prefix="/api", tags=["production"])


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "asset"


def _ensure_default_template(db: Session) -> None:
    """Seed the first original Remotion abstract gradient template if none exists."""
    existing = db.scalar(
        select(Template).where(Template.slug == "abstract-gradient-remotion")
    )
    if existing is not None:
        return

    default_tpl = Template(
        name="Abstract Gradient Motion",
        slug="abstract-gradient-remotion",
        category="abstract",
        engine=RenderEngine.REMOTION.value,
        entry_path="AbstractGradient",
        description=(
            "Original seamless-loop multi-lobe abstract gradient motion template "
            "built with Remotion & React. Zero third-party assets."
        ),
        default_params={
            "colors": ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"],
            "speed": 1,
            "seed": 42,
            "softness": 68,
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "duration_seconds": 10,
        },
        parameter_schema={
            "colors": "array<hex_color>",
            "speed": "integer (1-5 cycles per loop)",
            "seed": "integer (deterministic phase offset)",
            "softness": "integer (20-95 gradient lobe radius)",
            "width": "even integer",
            "height": "even integer",
            "fps": "integer (12-120)",
            "duration_seconds": "number (>0)",
        },
        is_active=True,
    )
    db.add(default_tpl)
    db.add(
        ActivityLog(
            entity_type="template",
            entity_id=default_tpl.id,
            action="seeded",
            summary="Registered default Remotion template 'Abstract Gradient Motion'",
            actor="system",
        )
    )
    db.commit()


def _template_to_response(t: Template) -> TemplateResponse:
    return TemplateResponse(
        id=t.id,
        name=t.name,
        slug=t.slug,
        category=t.category,
        engine=t.engine,
        entry_path=t.entry_path,
        description=t.description,
        default_params=dict(t.default_params or {}),
        parameter_schema=dict(t.parameter_schema or {}),
        is_active=t.is_active,
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


def _job_to_response(db: Session, job: ProductionJob) -> ProductionJobResponse:
    asset = db.get(Asset, job.asset_id)
    version = db.get(AssetVersion, job.asset_version_id) if job.asset_version_id else None
    template = db.get(Template, job.template_id) if job.template_id else None
    return ProductionJobResponse(
        id=job.id,
        asset_id=job.asset_id,
        asset_title=asset.title if asset else None,
        asset_version_id=job.asset_version_id,
        version_number=version.version_number if version else None,
        rendered_path=version.rendered_path if version else None,
        template_id=job.template_id,
        template_name=template.name if template else None,
        engine=job.engine,
        status=job.status,
        progress=job.progress,
        parameters=dict(job.parameters or {}),
        retry_count=job.retry_count,
        max_retries=job.max_retries,
        log_path=job.log_path,
        error_message=job.error_message,
        started_at=job.started_at,
        completed_at=job.completed_at,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


# ==================== TEMPLATES ====================


@router.get("/templates", response_model=list[TemplateResponse])
def list_templates(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[TemplateResponse]:
    _ensure_default_template(db)
    stmt = select(Template)
    if active_only:
        stmt = stmt.where(Template.is_active.is_(True))
    rows = db.scalars(stmt.order_by(Template.created_at.asc())).all()
    return [_template_to_response(t) for t in rows]


@router.post(
    "/templates", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED
)
def create_template(
    payload: TemplateCreate, db: Session = Depends(get_db)
) -> TemplateResponse:
    slug = _slugify(payload.slug)
    if db.scalar(select(Template).where(Template.slug == slug)):
        raise HTTPException(status_code=409, detail=f"Template slug '{slug}' already exists.")

    tpl = Template(
        name=payload.name.strip(),
        slug=slug,
        category=payload.category.strip(),
        engine=payload.engine.value,
        entry_path=payload.entry_path.strip(),
        description=payload.description.strip() if payload.description else None,
        default_params=payload.default_params,
        parameter_schema=payload.parameter_schema,
        is_active=True,
    )
    db.add(tpl)
    db.flush()
    db.add(
        ActivityLog(
            entity_type="template",
            entity_id=tpl.id,
            action="created",
            summary=f"Created template '{tpl.name}' ({tpl.engine})",
            actor="creative_director",
        )
    )
    db.commit()
    db.refresh(tpl)
    return _template_to_response(tpl)


@router.patch("/templates/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: str, payload: TemplateUpdate, db: Session = Depends(get_db)
) -> TemplateResponse:
    tpl = db.get(Template, template_id)
    if tpl is None:
        raise HTTPException(status_code=404, detail="Template not found")
    if payload.description is not None:
        tpl.description = payload.description.strip() or None
    if payload.default_params is not None:
        tpl.default_params = payload.default_params
    if payload.is_active is not None:
        tpl.is_active = payload.is_active
    db.commit()
    db.refresh(tpl)
    return _template_to_response(tpl)


# ==================== PRODUCTION JOBS ====================


@router.get("/production/jobs", response_model=ProductionJobListResponse)
def list_production_jobs(
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ProductionJobListResponse:
    stmt = select(ProductionJob)
    if status_filter:
        stmt = stmt.where(ProductionJob.status == status_filter)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(ProductionJob.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ProductionJobListResponse(
        items=[_job_to_response(db, j) for j in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/production/jobs",
    response_model=ProductionJobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_production_job(
    payload: ProductionJobCreate, db: Session = Depends(get_db)
) -> ProductionJobResponse:
    brief = db.get(CreativeBrief, payload.brief_id)
    if brief is None:
        raise HTTPException(status_code=404, detail="Creative brief not found")
    template = db.get(Template, payload.template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Template not found")

    # Find or create Asset linked to this Creative Brief
    asset = db.scalar(select(Asset).where(Asset.brief_id == brief.id))
    if asset is None:
        base_slug = _slugify(brief.title)
        slug = base_slug
        suffix = 2
        while db.scalar(select(Asset).where(Asset.slug == slug)) is not None:
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        asset = Asset(
            idea_id=brief.idea_id,
            brief_id=brief.id,
            title=brief.title,
            slug=slug,
            state=AssetState.QUEUED.value,
            current_version_number=0,
        )
        db.add(asset)
        db.flush()

    # Prevent duplicate active job execution for the same asset
    active_job = db.scalar(
        select(ProductionJob).where(
            ProductionJob.asset_id == asset.id,
            ProductionJob.status.in_([JobStatus.QUEUED.value, JobStatus.RUNNING.value]),
        )
    )
    if active_job is not None:
        raise HTTPException(
            status_code=409,
            detail=f"An active render job ({active_job.id}) is already {active_job.status} for this asset.",
        )

    # Every new render creates a new AssetVersion preserving previous versions
    next_version = asset.current_version_number + 1
    asset.current_version_number = next_version
    asset.state = AssetState.QUEUED.value

    brief_colors = (
        brief.color_palette if isinstance(brief.color_palette, list) and brief.color_palette else None
    )
    default_colors = (template.default_params or {}).get(
        "colors", ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"]
    )
    render_params = {
        "width": payload.width or brief.width,
        "height": payload.height or brief.height,
        "fps": payload.fps or brief.fps,
        "duration_seconds": payload.duration_seconds or brief.duration_seconds,
        "colors": payload.colors or brief_colors or default_colors,
        "speed": payload.speed,
        "seed": payload.seed,
        "softness": payload.softness,
        "palette": payload.palette or "aurora",
    }

    version = AssetVersion(
        asset_id=asset.id,
        template_id=template.id,
        version_number=next_version,
        state=AssetState.QUEUED.value,
        render_params=render_params,
    )
    db.add(version)
    db.flush()

    chosen_engine = payload.engine.value if payload.engine else template.engine
    job = ProductionJob(
        asset_id=asset.id,
        asset_version_id=version.id,
        template_id=template.id,
        engine=chosen_engine,
        status=JobStatus.QUEUED.value,
        progress=0.0,
        parameters=render_params,
    )
    db.add(job)
    db.flush()

    db.add(
        ActivityLog(
            entity_type="production_job",
            entity_id=job.id,
            action="queued",
            summary=f"Queued render job for '{asset.title}' v{next_version} ({chosen_engine})",
            details={"version_number": next_version, "params": render_params},
            actor="creative_director",
        )
    )
    db.commit()
    db.refresh(job)

    if payload.auto_start:
        trigger_worker_in_background(SessionLocal)

    return _job_to_response(db, job)


@router.post("/production/jobs/{job_id}/cancel", response_model=ProductionJobResponse)
def cancel_production_job(
    job_id: str, db: Session = Depends(get_db)
) -> ProductionJobResponse:
    job = db.get(ProductionJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Production job not found")
    if job.status not in {JobStatus.QUEUED.value, JobStatus.RUNNING.value}:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel job in '{job.status}' state.",
        )

    job.status = JobStatus.CANCELLED.value
    job.completed_at = datetime.now(timezone.utc)
    if job.asset_version_id:
        version = db.get(AssetVersion, job.asset_version_id)
        if version:
            version.state = AssetState.FAILED.value
    asset = db.get(Asset, job.asset_id)
    if asset:
        asset.state = AssetState.FAILED.value

    db.add(
        ActivityLog(
            entity_type="production_job",
            entity_id=job.id,
            action="cancelled",
            summary=f"Cancelled production job {job.id}",
            actor="creative_director",
        )
    )
    db.commit()
    db.refresh(job)
    return _job_to_response(db, job)


@router.post(
    "/production/jobs/{job_id}/retry",
    response_model=ProductionJobResponse,
    status_code=status.HTTP_201_CREATED,
)
def retry_production_job(
    job_id: str,
    auto_start: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> ProductionJobResponse:
    old_job = db.get(ProductionJob, job_id)
    if old_job is None:
        raise HTTPException(status_code=404, detail="Production job not found")
    if old_job.status not in {JobStatus.FAILED.value, JobStatus.CANCELLED.value}:
        raise HTTPException(
            status_code=400,
            detail=f"Only failed or cancelled jobs can be retried (current: '{old_job.status}').",
        )

    asset = db.get(Asset, old_job.asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Associated asset not found")

    # Prevent duplicate active job
    active_job = db.scalar(
        select(ProductionJob).where(
            ProductionJob.asset_id == asset.id,
            ProductionJob.status.in_([JobStatus.QUEUED.value, JobStatus.RUNNING.value]),
        )
    )
    if active_job is not None:
        raise HTTPException(
            status_code=409,
            detail=f"Asset already has an active job ({active_job.id}).",
        )

    # Create a new version to preserve failed attempt history
    next_version = asset.current_version_number + 1
    asset.current_version_number = next_version
    asset.state = AssetState.QUEUED.value

    new_version = AssetVersion(
        asset_id=asset.id,
        template_id=old_job.template_id,
        version_number=next_version,
        state=AssetState.QUEUED.value,
        render_params=dict(old_job.parameters or {}),
    )
    db.add(new_version)
    db.flush()

    new_job = ProductionJob(
        asset_id=asset.id,
        asset_version_id=new_version.id,
        template_id=old_job.template_id,
        engine=old_job.engine,
        status=JobStatus.QUEUED.value,
        progress=0.0,
        parameters=dict(old_job.parameters or {}),
        retry_count=old_job.retry_count + 1,
        max_retries=old_job.max_retries,
    )
    db.add(new_job)
    db.flush()

    db.add(
        ActivityLog(
            entity_type="production_job",
            entity_id=new_job.id,
            action="retried",
            summary=f"Retried render for '{asset.title}' as v{next_version} (from job {old_job.id})",
            actor="creative_director",
        )
    )
    db.commit()
    db.refresh(new_job)

    if auto_start:
        trigger_worker_in_background(SessionLocal)

    return _job_to_response(db, new_job)


@router.get("/production/jobs/{job_id}/logs", response_model=JobLogResponse)
def get_production_job_logs(
    job_id: str, db: Session = Depends(get_db)
) -> JobLogResponse:
    job = db.get(ProductionJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Production job not found")

    if not job.log_path:
        return JobLogResponse(
            job_id=job.id,
            log_path=None,
            content="No log output recorded yet (job is queued or has not started).",
        )

    logs_root = (PROJECT_ROOT / "data" / "logs").resolve()
    full_path = (PROJECT_ROOT / job.log_path).resolve()
    if logs_root not in full_path.parents:
        raise HTTPException(status_code=403, detail="Log path outside allowed directory.")

    if not full_path.exists():
        return JobLogResponse(
            job_id=job.id,
            log_path=job.log_path,
            content="Log file not found on disk.",
        )

    content = full_path.read_text(encoding="utf-8", errors="replace")
    return JobLogResponse(job_id=job.id, log_path=job.log_path, content=content)

