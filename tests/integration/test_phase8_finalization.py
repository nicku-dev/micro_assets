"""Integration tests for Phase 8: Asset Library, Manual-Upload ZIP Export, and SQLite Online Backup."""

from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.config import PROJECT_ROOT
from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from app.models import Asset, AssetMetadata, AssetVersion, Idea
from scripts.backup_db import backup_sqlite_database
from shared.enums import AssetState, MetadataStatus


@pytest.fixture()
def client_and_factory(tmp_path: Path):
    db_file = tmp_path / "test_phase8.db"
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
        yield test_client, TestingSession, db_file

    engine.dispose()


def test_asset_library_and_export_package(client_and_factory) -> None:
    client, factory, _ = client_and_factory

    db = factory()
    try:
        idea = Idea(title="Crystal Wave", niche="abstract", selected=True)
        db.add(idea)
        db.flush()

        asset = Asset(
            idea_id=idea.id,
            title="Crystal Wave",
            slug="crystal-wave-test",
            category="motion_video",
            state=AssetState.APPROVED.value,
            current_version_number=2,
        )
        db.add(asset)
        db.flush()

        v_rej = AssetVersion(
            asset_id=asset.id,
            version_number=1,
            state=AssetState.REJECTED.value,
        )
        v_app = AssetVersion(
            asset_id=asset.id,
            version_number=2,
            state=AssetState.APPROVED.value,
            approved_path="data/assets/approved/crystal-wave-test_v002_approved.mp4",
        )
        db.add_all([v_rej, v_app])
        db.flush()

        db.add(
            AssetMetadata(
                asset_version_id=v_app.id,
                status=MetadataStatus.REVIEWED.value,
                title="Crystal Wave Seamless Loop",
                description="Clean abstract crystal gradient loop.",
                keywords=["crystal", "wave", "abstract"],
            )
        )
        db.commit()
        v_rej_id = v_rej.id
        v_app_id = v_app.id
    finally:
        db.close()

    approved_file = PROJECT_ROOT / "data/assets/approved/crystal-wave-test_v002_approved.mp4"
    approved_file.parent.mkdir(parents=True, exist_ok=True)
    approved_file.write_bytes(b"fake-approved-mp4-bytes")

    export_file: Path | None = None
    try:
        # 1. Asset library lists the asset with version_count=2 and can_export=True
        list_res = client.get("/api/assets?q=crystal")
        assert list_res.status_code == 200
        body = list_res.json()
        assert body["total"] == 1
        assert body["items"][0]["version_count"] == 2
        assert body["items"][0]["can_export"] is True

        # 2. Rejected version cannot be exported (409)
        bad_exp = client.post(f"/api/assets/versions/{v_rej_id}/export")
        assert bad_exp.status_code == 409

        # 3. Approved version exports valid ZIP containing MP4 + metadata.json + README_UPLOAD.txt
        exp_res = client.post(f"/api/assets/versions/{v_app_id}/export")
        assert exp_res.status_code == 200
        exp = exp_res.json()
        export_file = PROJECT_ROOT / exp["export_path"]
        assert export_file.exists()

        with zipfile.ZipFile(export_file, "r") as zf:
            names = set(zf.namelist())
            assert "metadata.json" in names
            assert "README_UPLOAD.txt" in names
            assert "crystal-wave-test_v002.mp4" in names

        # 4. Download endpoint serves the ZIP safely
        dl_res = client.get(exp["download_url"])
        assert dl_res.status_code == 200
        assert dl_res.headers["content-type"].startswith("application/zip")
    finally:
        approved_file.unlink(missing_ok=True)
        if export_file:
            export_file.unlink(missing_ok=True)


def test_sqlite_online_backup_integrity(client_and_factory, tmp_path: Path) -> None:
    _, _, db_file = client_and_factory
    backup_dir = tmp_path / "backups"
    dest, size, integrity = backup_sqlite_database(db_path=db_file, backup_dir=backup_dir)
    assert dest.exists()
    assert size > 0
    assert integrity.lower() == "ok"

