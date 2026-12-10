"""Integration tests for Phase 4: Templates, Production Jobs, Worker Queue, Versioning, Cancel/Retry."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.config import PROJECT_ROOT
from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from services.worker import process_next_job


@pytest.fixture()
def client_and_factory(tmp_path: Path):
    db_file = tmp_path / "test_phase4.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app = create_app()

    def _override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client, TestingSession

    engine.dispose()


def test_templates_and_production_job_lifecycle(client_and_factory) -> None:
    client, session_factory = client_and_factory

    # 1. GET /api/templates auto-seeds built-in Remotion templates including AbstractGradient
    tpl_res = client.get("/api/templates")
    assert tpl_res.status_code == 200
    templates = tpl_res.json()
    assert len(templates) >= 2
    tpl = next(t for t in templates if t["slug"] == "abstract-gradient-remotion")
    assert tpl["engine"] == "remotion"

    # 2. Create Idea -> Creative Brief
    idea = client.post(
        "/api/ideas",
        json={"title": "Test Phase 4 Gradient", "niche": "abstract"},
    ).json()
    brief = client.post(
        "/api/briefs",
        json={
            "idea_id": idea["id"],
            "title": "Phase 4 Render Test",
            "concept": "Short deterministic loop for worker test",
            "visual_style": "abstract",
            "motion_type": "gradient",
            "width": 320,
            "height": 240,
            "fps": 12,
            "duration_seconds": 1.0,
        },
    ).json()

    # 3. Queue a job (auto_start=False so we test duplicate guard & cancel deterministically)
    job1_res = client.post(
        "/api/production/jobs",
        json={
            "brief_id": brief["id"],
            "template_id": tpl["id"],
            "engine": "python_procedural",
            "width": 320,
            "height": 240,
            "fps": 12,
            "duration_seconds": 1.0,
            "auto_start": False,
        },
    )
    assert job1_res.status_code == 201
    job1 = job1_res.json()
    assert job1["status"] == "queued"
    assert job1["version_number"] == 1

    # 4. Duplicate active job on same asset must return 409 Conflict
    dup_res = client.post(
        "/api/production/jobs",
        json={
            "brief_id": brief["id"],
            "template_id": tpl["id"],
            "auto_start": False,
        },
    )
    assert dup_res.status_code == 409

    # 5. Cancel job1
    cancel_res = client.post(f"/api/production/jobs/{job1['id']}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    # 6. Retry creates a NEW version (v2), preserving v1!
    retry_res = client.post(f"/api/production/jobs/{job1['id']}/retry?auto_start=false")
    assert retry_res.status_code == 201
    job2 = retry_res.json()
    assert job2["version_number"] == 2
    assert job2["retry_count"] == 1
    assert job2["status"] == "queued"

    # 7. Process job2 via worker -> produces real MP4 + log file
    processed_id = process_next_job(session_factory)
    assert processed_id == job2["id"]

    jobs_after = client.get("/api/production/jobs").json()["items"]
    completed = next(j for j in jobs_after if j["id"] == job2["id"])
    assert completed["status"] == "succeeded"
    assert completed["progress"] == 100.0
    assert completed["rendered_path"] is not None

    rendered_file = PROJECT_ROOT / completed["rendered_path"]
    assert rendered_file.exists()
    assert rendered_file.stat().st_size > 0

    # 8. Logs endpoint returns real persisted log content
    logs_res = client.get(f"/api/production/jobs/{job2['id']}/logs")
    assert logs_res.status_code == 200
    assert "Render succeeded" in logs_res.json()["content"]

    # Clean up test-generated media & log artifacts
    rendered_file.unlink(missing_ok=True)
    if completed["log_path"]:
        (PROJECT_ROOT / completed["log_path"]).unlink(missing_ok=True)

