"""Persistent SQLite-backed background worker for production render jobs."""

from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
import threading
import time

PROJECT_ROOT = Path(__file__).resolve().parents[2]
API_DIR = PROJECT_ROOT / "apps" / "api"
for p in (str(PROJECT_ROOT), str(API_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    ActivityLog,
    Asset,
    AssetVersion,
    ProductionJob,
    Template,
)
from services.production import (  # noqa: E402
    RenderCancelledError,
    render_with_python_procedural,
    render_with_remotion,
)
from services.quality_control.pipeline import (  # noqa: E402
    execute_qc_and_metadata_for_version,
)
from shared.enums import AssetState, JobStatus, RenderEngine  # noqa: E402

logger = logging.getLogger("microstock.worker")

_worker_lock = threading.Lock()
_worker_thread: threading.Thread | None = None


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def process_next_job(session_factory: sessionmaker = SessionLocal) -> str | None:
    """Claim and process a single queued ProductionJob. Returns processed job_id or None."""
    db = session_factory()
    job_id: str | None = None
    try:
        job = db.scalar(
            select(ProductionJob)
            .where(ProductionJob.status == JobStatus.QUEUED.value)
            .order_by(ProductionJob.created_at.asc())
            .limit(1)
        )
        if job is None:
            return None

        job_id = job.id
        asset = db.get(Asset, job.asset_id)
        version = db.get(AssetVersion, job.asset_version_id) if job.asset_version_id else None
        template = db.get(Template, job.template_id) if job.template_id else None

        if asset is None or version is None:
            job.status = JobStatus.FAILED.value
            job.error_message = "Associated asset or asset_version record is missing."
            job.completed_at = _utc_now()
            db.commit()
            return job_id

        # Mark job running
        log_path = PROJECT_ROOT / "data" / "logs" / f"job_{job.id}.log"
        output_filename = f"{asset.slug}_v{version.version_number:03d}.mp4"
        output_path = PROJECT_ROOT / "data" / "assets" / "rendered" / output_filename

        job.status = JobStatus.RUNNING.value
        job.progress = 5.0
        job.started_at = _utc_now()
        job.log_path = log_path.relative_to(PROJECT_ROOT).as_posix()
        job.error_message = None

        asset.state = AssetState.GENERATING.value
        version.state = AssetState.GENERATING.value

        db.add(
            ActivityLog(
                entity_type="production_job",
                entity_id=job.id,
                action="started",
                summary=f"Started rendering {asset.title} v{version.version_number} ({job.engine})",
                actor="worker",
            )
        )
        db.commit()

        params = dict(job.parameters or {})
        composition_id = (
            template.entry_path if template and template.entry_path else "AbstractGradient"
        )
        engine_name = job.engine

        def _update_progress(pct: float) -> None:
            prog_db = session_factory()
            try:
                j = prog_db.get(ProductionJob, job_id)
                if j and j.status == JobStatus.RUNNING.value:
                    j.progress = pct
                    prog_db.commit()
            finally:
                prog_db.close()

        def _check_cancelled() -> bool:
            check_db = session_factory()
            try:
                j = check_db.get(ProductionJob, job_id)
                return j is None or j.status == JobStatus.CANCELLED.value
            finally:
                check_db.close()

        try:
            if engine_name == RenderEngine.PYTHON_PROCEDURAL.value:
                result = render_with_python_procedural(
                    output_path=output_path,
                    log_path=log_path,
                    params=params,
                    on_progress=_update_progress,
                    is_cancelled=_check_cancelled,
                )
            else:
                result = render_with_remotion(
                    composition_id=composition_id,
                    output_path=output_path,
                    log_path=log_path,
                    params=params,
                    on_progress=_update_progress,
                    is_cancelled=_check_cancelled,
                )

            db.refresh(job)
            db.refresh(asset)
            db.refresh(version)

            if job.status == JobStatus.CANCELLED.value:
                return job_id

            rel_rendered = result.output_path.relative_to(PROJECT_ROOT).as_posix()
            version.rendered_path = rel_rendered
            version.state = AssetState.QC.value
            asset.state = AssetState.QC.value

            job.status = JobStatus.SUCCEEDED.value
            job.progress = 100.0
            job.completed_at = _utc_now()

            db.add(
                ActivityLog(
                    entity_type="production_job",
                    entity_id=job.id,
                    action="succeeded",
                    summary=f"Rendered {asset.title} v{version.version_number} -> {rel_rendered}",
                    details={"rendered_path": rel_rendered, "engine": result.engine},
                    actor="worker",
                )
            )
            db.commit()

            # Automatically run Technical QC (FFprobe + preview/thumbnail) & draft metadata
            execute_qc_and_metadata_for_version(
                db=db,
                version=version,
                production_job_id=job.id,
                actor="worker",
            )
            return job_id

        except RenderCancelledError:
            db.refresh(job)
            db.refresh(asset)
            db.refresh(version)
            job.status = JobStatus.CANCELLED.value
            job.completed_at = _utc_now()
            version.state = AssetState.FAILED.value
            asset.state = AssetState.FAILED.value
            db.add(
                ActivityLog(
                    entity_type="production_job",
                    entity_id=job.id,
                    action="cancelled",
                    summary=f"Cancelled render job for {asset.title} v{version.version_number}",
                    actor="worker",
                )
            )
            db.commit()
            return job_id

        except Exception as exc:
            logger.exception("Production job %s failed", job_id)
            db.refresh(job)
            db.refresh(asset)
            db.refresh(version)
            job.status = JobStatus.FAILED.value
            job.error_message = str(exc)
            job.completed_at = _utc_now()
            version.state = AssetState.FAILED.value
            asset.state = AssetState.FAILED.value
            db.add(
                ActivityLog(
                    entity_type="production_job",
                    entity_id=job.id,
                    action="failed",
                    summary=f"Render failed for {asset.title} v{version.version_number}: {exc}",
                    actor="worker",
                )
            )
            db.commit()
            return job_id
    finally:
        db.close()


def _drain_queue(session_factory: sessionmaker) -> None:
    while True:
        processed = process_next_job(session_factory)
        if processed is None:
            break


def trigger_worker_in_background(session_factory: sessionmaker = SessionLocal) -> None:
    """Start a single non-duplicating daemon thread to drain queued jobs."""
    global _worker_thread
    with _worker_lock:
        if _worker_thread is not None and _worker_thread.is_alive():
            return
        _worker_thread = threading.Thread(
            target=_drain_queue,
            args=(session_factory,),
            name="microstock-render-worker",
            daemon=True,
        )
        _worker_thread.start()


def run_worker_forever(poll_interval: float = 2.0) -> None:
    """Standalone worker loop for running in a dedicated process."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger.info("Microstock Engine Worker started (poll=%.1fs)", poll_interval)
    while True:
        processed = process_next_job(SessionLocal)
        if processed is None:
            time.sleep(poll_interval)


if __name__ == "__main__":
    run_worker_forever()

