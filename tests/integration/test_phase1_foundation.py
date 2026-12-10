"""Integration tests for Phase 1 Foundation: 17 SQLite tables, FK enforcement, and /api/health."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from app.models import Asset, AssetVersion, CreativeBrief, Idea

EXPECTED_TABLES = sorted(
    [
        "ideas",
        "research_reports",
        "keywords",
        "idea_keywords",
        "creative_briefs",
        "templates",
        "assets",
        "asset_versions",
        "production_jobs",
        "qc_reports",
        "metadata",
        "reviews",
        "marketplace_accounts",
        "upload_records",
        "sales_records",
        "activity_logs",
        "app_settings",
    ]
)


@pytest.fixture()
def temp_db_session(tmp_path: Path):
    db_file = tmp_path / "test_microstock.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session, engine
    finally:
        session.close()
        engine.dispose()


def test_all_17_tables_created(temp_db_session) -> None:
    _, engine = temp_db_session
    inspector = inspect(engine)
    actual_tables = sorted(inspector.get_table_names())
    assert actual_tables == EXPECTED_TABLES
    assert len(actual_tables) == 17


def test_foreign_keys_and_version_history_enforced(temp_db_session) -> None:
    session, _ = temp_db_session

    # Foreign key violation must raise IntegrityError
    bad_brief = CreativeBrief(
        idea_id="non-existent-idea-id",
        title="Invalid Brief",
        concept="Should fail FK check",
        visual_style="abstract",
        motion_type="gradient",
    )
    session.add(bad_brief)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    # Valid chain: Idea -> CreativeBrief -> Asset -> AssetVersion v1 & v2
    idea = Idea(title="Aurora Silk Loop", niche="abstract backgrounds")
    session.add(idea)
    session.flush()

    brief = CreativeBrief(
        idea_id=idea.id,
        title="Aurora Silk Brief",
        concept="Slow organic aurora gradient loop",
        visual_style="minimal abstract",
        motion_type="fluid gradient",
    )
    session.add(brief)
    session.flush()

    asset = Asset(idea_id=idea.id, brief_id=brief.id, title="Aurora Silk", slug="aurora-silk")
    session.add(asset)
    session.flush()

    v1 = AssetVersion(asset_id=asset.id, version_number=1)
    v2 = AssetVersion(asset_id=asset.id, version_number=2)
    session.add_all([v1, v2])
    session.commit()

    session.refresh(asset)
    assert len(asset.versions) == 2
    assert [v.version_number for v in asset.versions] == [1, 2]


def test_health_endpoint(temp_db_session) -> None:
    session, _ = temp_db_session
    app = create_app()

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "healthy"
        assert body["database"]["status"] == "connected"
        assert body["database"]["table_count"] == 17
        assert sorted(body["database"]["tables"]) == EXPECTED_TABLES
        assert set(body["tools"].keys()) == {"ffmpeg", "ffprobe", "node", "npm"}

