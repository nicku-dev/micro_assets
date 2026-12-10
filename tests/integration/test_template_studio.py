"""Integration tests for Dynamic Motion Template Studio & Neon Wireframe Wave."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_template_studio.db"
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
        yield test_client

    engine.dispose()


def test_template_registry_and_neon_wireframe_schema(client: TestClient) -> None:
    res = client.get("/api/templates")
    assert res.status_code == 200
    templates = res.json()
    slugs = {t["slug"] for t in templates}
    assert "abstract-gradient-remotion" in slugs
    assert "neon-wireframe-wave" in slugs
    assert "plexus-silhouette" in slugs

    plexus = next(t for t in templates if t["slug"] == "plexus-silhouette")
    assert plexus["entry_path"] == "PlexusSilhouette"
    assert plexus["default_params"]["silhouette"] == "stag_head"
    assert plexus["default_params"]["loopMode"] is True

    neon = next(t for t in templates if t["slug"] == "neon-wireframe-wave")
    assert neon["entry_path"] == "NeonWireframeWave"
    assert neon["default_params"]["width"] == 1920
    assert neon["default_params"]["height"] == 1080
    assert neon["default_params"]["fps"] == 30
    assert neon["default_params"]["duration_seconds"] == 10
    assert neon["default_params"]["loopMode"] is True

    # Schema endpoint returns structured fields for dynamic form rendering
    schema_res = client.get(f"/api/templates/{neon['id']}/schema")
    assert schema_res.status_code == 200
    fields = schema_res.json()["parameter_schema"]["fields"]
    field_keys = {f["key"] for f in fields}
    for required_key in [
        "backgroundColor",
        "primaryMeshColor",
        "secondaryMeshColor",
        "accentColor",
        "glowIntensity",
        "lineOpacity",
        "lineThickness",
        "waveAmplitude",
        "waveFrequency",
        "waveDensity",
        "waveLayers",
        "horizontalSpread",
        "verticalPosition",
        "animationSpeed",
        "wavePhase",
        "motionComplexity",
        "loopMode",
        "seed",
        "width",
        "height",
        "fps",
        "duration_seconds",
    ]:
        assert required_key in field_keys

    # Untrusted Remotion composition registration is blocked (422)
    bad_reg = client.post(
        "/api/templates",
        json={
            "name": "Untrusted Script",
            "slug": "untrusted-script",
            "category": "abstract",
            "engine": "remotion",
            "entry_path": "ArbitraryUserCode",
        },
    )
    assert bad_reg.status_code == 422


def test_dynamic_validation_presets_and_queue_integration(client: TestClient) -> None:
    templates = client.get("/api/templates").json()
    neon = next(t for t in templates if t["slug"] == "neon-wireframe-wave")

    # 1. Valid defaults pass
    val_ok = client.post(
        f"/api/templates/{neon['id']}/validate",
        json={"config": neon["default_params"]},
    )
    assert val_ok.status_code == 200
    assert val_ok.json()["valid"] is True
    assert val_ok.json()["estimated_output"]["total_frames"] == 300

    # 2. Invalid color & odd width fail validation cleanly
    val_bad = client.post(
        f"/api/templates/{neon['id']}/validate",
        json={
            "config": {
                "primaryMeshColor": "not-a-hex",
                "width": 1921,
                "waveLayers": 99,
            }
        },
    )
    assert val_bad.status_code == 200
    body = val_bad.json()
    assert body["valid"] is False
    assert len(body["errors"]) >= 3

    # 3. Save, list, and delete presets
    save_res = client.post(
        f"/api/templates/{neon['id']}/presets",
        json={
            "name": "Cyberpunk Horizon",
            "config": {
                **neon["default_params"],
                "primaryMeshColor": "#FF00AA",
                "waveAmplitude": 110,
                "seed": 777,
            },
        },
    )
    assert save_res.status_code == 201
    preset = save_res.json()
    assert preset["name"] == "Cyberpunk Horizon"
    assert preset["config"]["seed"] == 777

    presets = client.get(f"/api/templates/{neon['id']}/presets").json()
    assert len(presets) == 1

    # 4. Submit production job with NeonWireframeWave dynamic params & preserve versions
    idea = client.post(
        "/api/ideas", json={"title": "Neon Wave Stock", "niche": "futuristic"}
    ).json()
    brief = client.post(
        "/api/briefs",
        json={
            "idea_id": idea["id"],
            "title": "Neon Wave 1080p",
            "concept": "3D neon magenta wireframe wave",
            "visual_style": "futuristic",
            "motion_type": "3d wireframe",
        },
    ).json()

    job_res = client.post(
        "/api/production/jobs",
        json={
            "brief_id": brief["id"],
            "template_id": neon["id"],
            "template_params": preset["config"],
            "auto_start": False,
        },
    )
    assert job_res.status_code == 201
    job = job_res.json()
    assert job["version_number"] == 1
    assert job["parameters"]["primaryMeshColor"] == "#FF00AA"
    assert job["parameters"]["waveAmplitude"] == 110
    assert job["parameters"]["loopMode"] is True

    # Delete preset
    del_res = client.delete(f"/api/templates/{neon['id']}/presets/{preset['id']}")
    assert del_res.status_code == 200
    assert client.get(f"/api/templates/{neon['id']}/presets").json() == []

