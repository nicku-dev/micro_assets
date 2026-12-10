"""Integration tests for Phase 5: FFprobe Technical QC, FFmpeg Preview/Thumbnail, Metadata Studio, Media API."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.config import PROJECT_ROOT
from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from app.models import AssetVersion
from services.worker import process_next_job


@pytest.fixture()
def client_and_factory(tmp_path: Path):
    db_file = tmp_path / "test_phase5.db"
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


def test_render_triggers_qc_preview_and_metadata_draft(client_and_factory) -> None:
    client, session_factory = client_and_factory

    tpl = client.get("/api/templates").json()[0]
    idea = client.post(
        "/api/ideas",
        json={
            "title": "Ocean Mist Loop",
            "niche": "calm corporate backgrounds",
            "keywords": ["ocean", "calm", "gradient"],
        },
    ).json()
    brief = client.post(
        "/api/briefs",
        json={
            "idea_id": idea["id"],
            "title": "Ocean Mist QC Test",
            "concept": "Smooth teal ocean gradient loop",
            "visual_style": "Minimal Abstract",
            "motion_type": "Fluid Drift",
            "width": 320,
            "height": 240,
            "fps": 12,
            "duration_seconds": 1.0,
        },
    ).json()

    job = client.post(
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
    ).json()

    # Worker renders MP4 and automatically runs FFprobe QC + FFmpeg preview/thumb + Metadata draft
    assert process_next_job(session_factory) == job["id"]

    version_id = job["asset_version_id"]

    # 1. Verify QC report recorded and passed technical checks, while visual QC stays not_checked
    qc_reports = client.get(f"/api/qc/reports?asset_version_id={version_id}").json()
    assert len(qc_reports) == 1
    qc = qc_reports[0]
    assert qc["technical_status"] == "passed"
    assert qc["visual_status"] == "not_checked"
    assert qc["file_exists"] is True
    assert qc["file_readable"] is True
    assert qc["width"] == 320
    assert qc["height"] == 240
    assert qc["codec"] == "h264"
    assert qc["has_audio_stream"] is False
    assert qc["preview_generated"] is True

    # 2. Verify Dashboard Overview now shows 1 asset waiting for review (NEEDS_REVIEW)
    overview = client.get("/api/dashboard/overview").json()
    assert overview["stats"]["assets_waiting_review"] == 1
    assert overview["stats"]["qc_failures"] == 0

    # 3. Verify Metadata Studio auto-generated an editable draft with Adobe Stock & Pond5 blocks
    meta_res = client.get(f"/api/metadata/versions/{version_id}")
    assert meta_res.status_code == 200
    meta = meta_res.json()
    assert meta["status"] == "draft"
    assert "ocean" in meta["keywords"]
    assert "adobe_stock" in meta["marketplace_metadata"]
    assert "pond5" in meta["marketplace_metadata"]

    # 4. Edit metadata draft via PATCH
    patch_res = client.patch(
        f"/api/metadata/versions/{version_id}",
        json={
            "title": "Ocean Mist Minimal Abstract Loop",
            "keywords": ["ocean", "mist", "abstract", "seamless loop"],
            "status": "reviewed",
        },
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["title"] == "Ocean Mist Minimal Abstract Loop"
    assert patch_res.json()["status"] == "reviewed"

    # 5. Verify media streaming endpoint serves preview & thumbnail safely
    db = session_factory()
    try:
        v = db.get(AssetVersion, version_id)
        assert v is not None
        assert v.preview_path is not None
        assert v.thumbnail_path is not None
        preview_name = Path(v.preview_path).name
        thumb_name = Path(v.thumbnail_path).name
        rendered_path = v.rendered_path
    finally:
        db.close()

    prev_resp = client.get(f"/api/media/preview/{preview_name}")
    assert prev_resp.status_code == 200
    assert prev_resp.headers["content-type"].startswith("video/mp4")

    thumb_resp = client.get(f"/api/media/thumbnail/{thumb_name}")
    assert thumb_resp.status_code == 200
    assert thumb_resp.headers["content-type"].startswith("image/jpeg")

    # Path traversal must be rejected
    bad_resp = client.get("/api/media/preview/..%2F..%2F.env")
    assert bad_resp.status_code in {400, 404}

    # Cleanup generated test artifacts
    for rel in [rendered_path, v.preview_path, v.thumbnail_path]:
        if rel:
            (PROJECT_ROOT / rel).unlink(missing_ok=True)
    jobs_now = client.get("/api/production/jobs").json()["items"]
    for j in jobs_now:
        if j["log_path"]:
            (PROJECT_ROOT / j["log_path"]).unlink(missing_ok=True)

