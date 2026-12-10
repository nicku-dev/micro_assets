"""Integration tests for Phase 2 Dashboard Overview endpoint."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from app.models import (
    ActivityLog,
    Asset,
    AssetVersion,
    Idea,
    ProductionJob,
    QCReport,
)
from shared.enums import AssetState, JobStatus, QCStatus


@pytest.fixture()
def client_and_session(tmp_path: Path):
    db_file = tmp_path / "test_dashboard.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()

    app = create_app()

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client, session

    session.close()
    engine.dispose()


def test_dashboard_overview_empty_database(client_and_session) -> None:
    client, _ = client_and_session
    res = client.get("/api/dashboard/overview")
    assert res.status_code == 200
    body = res.json()
    assert body["stats"] == {
        "total_ideas": 0,
        "selected_ideas": 0,
        "production_jobs": 0,
        "jobs_rendering": 0,
        "qc_failures": 0,
        "assets_waiting_review": 0,
        "approved_assets": 0,
        "ready_to_upload_assets": 0,
    }
    assert body["recent_activities"] == []


def test_dashboard_overview_real_counts_and_activities(client_and_session) -> None:
    client, session = client_and_session

    idea1 = Idea(title="Liquid Neon Waves", niche="abstract", selected=True)
    idea2 = Idea(title="Minimal Grid Loop", niche="corporate", selected=False)
    session.add_all([idea1, idea2])
    session.flush()

    asset = Asset(idea_id=idea1.id, title="Liquid Neon", slug="liquid-neon")
    session.add(asset)
    session.flush()

    v1 = AssetVersion(
        asset_id=asset.id, version_number=1, state=AssetState.NEEDS_REVIEW.value
    )
    v2 = AssetVersion(
        asset_id=asset.id, version_number=2, state=AssetState.APPROVED.value
    )
    v3 = AssetVersion(
        asset_id=asset.id, version_number=3, state=AssetState.READY_TO_UPLOAD.value
    )
    session.add_all([v1, v2, v3])
    session.flush()

    job_running = ProductionJob(
        asset_id=asset.id,
        asset_version_id=v1.id,
        status=JobStatus.RUNNING.value,
        progress=45.0,
    )
    job_done = ProductionJob(
        asset_id=asset.id,
        asset_version_id=v2.id,
        status=JobStatus.SUCCEEDED.value,
        progress=100.0,
    )
    session.add_all([job_running, job_done])
    session.flush()

    qc_fail = QCReport(
        asset_version_id=v1.id,
        production_job_id=job_running.id,
        technical_status=QCStatus.FAILED.value,
    )
    qc_pass = QCReport(
        asset_version_id=v2.id,
        production_job_id=job_done.id,
        technical_status=QCStatus.PASSED.value,
    )
    session.add_all([qc_fail, qc_pass])

    log1 = ActivityLog(
        entity_type="idea",
        entity_id=idea1.id,
        action="created",
        summary="Created idea Liquid Neon Waves",
        actor="creative_director",
    )
    session.add(log1)
    session.commit()

    res = client.get("/api/dashboard/overview")
    assert res.status_code == 200
    body = res.json()

    assert body["stats"] == {
        "total_ideas": 2,
        "selected_ideas": 1,
        "production_jobs": 2,
        "jobs_rendering": 1,
        "qc_failures": 1,
        "assets_waiting_review": 1,
        "approved_assets": 1,
        "ready_to_upload_assets": 1,
    }
    assert len(body["recent_activities"]) == 1
    assert body["recent_activities"][0]["summary"] == "Created idea Liquid Neon Waves"

