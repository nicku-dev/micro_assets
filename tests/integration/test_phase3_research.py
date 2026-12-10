"""Integration tests for Phase 3: Ideas, Research Reports, Keywords, and Creative Briefs."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_phase3.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()

    app = create_app()

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client

    session.close()
    engine.dispose()


def test_full_research_to_brief_workflow(client: TestClient) -> None:
    # 1. Provider status works without API key
    status_res = client.get("/api/research/provider-status")
    assert status_res.status_code == 200
    assert status_res.json()["provider_name"] == "local_heuristic"

    # 2. Create manual idea with keywords & visual references
    idea_res = client.post(
        "/api/ideas",
        json={
            "title": "Soft Aurora Gradient",
            "category": "motion_video",
            "niche": "SaaS Hero Backgrounds",
            "description": "Calm looping aurora mesh for landing pages",
            "visual_references": ["https://example.com/ref-1"],
            "keywords": ["Aurora", "Gradient", "Seamless Loop", "aurora"],
            "research_notes": "Clean copy space on left side",
            "priority": "high",
        },
    )
    assert idea_res.status_code == 201
    idea = idea_res.json()
    assert idea["status"] == "IDEA"
    assert idea["selected"] is False
    # Keywords deduplicated and lowercased
    assert sorted(idea["keywords"]) == ["aurora", "gradient", "seamless loop"]

    # 3. Run AI-assisted research linked to that idea
    ai_res = client.post(
        "/api/research/ai-assist",
        json={
            "topic": "Soft Aurora Gradient",
            "niche": "SaaS Hero Backgrounds",
            "idea_id": idea["id"],
        },
    )
    assert ai_res.status_code == 201
    report = ai_res.json()
    assert report["method"] == "ai_assisted"
    assert "not be treated as verified marketplace sales data" in report["disclaimer"].lower()
    assert len(report["motion_concepts"]) >= 3

    # Idea should now be marked RESEARCHED
    idea_after_research = client.get(f"/api/ideas/{idea['id']}").json()
    assert idea_after_research["status"] == "RESEARCHED"

    # 4. Select the idea in Idea Library
    select_res = client.patch(
        f"/api/ideas/{idea['id']}",
        json={"selected": True, "selection_notes": "Strong commercial versatility"},
    )
    assert select_res.status_code == 200
    assert select_res.json()["selected"] is True
    assert select_res.json()["status"] == "SELECTED"

    # 5. Search & filter in Idea Library
    list_res = client.get("/api/ideas?q=aurora&selected=true&priority=high")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # 6. Validate Creative Brief rejects odd dimensions
    bad_brief = client.post(
        "/api/briefs",
        json={
            "idea_id": idea["id"],
            "title": "Odd Dim Brief",
            "concept": "Should fail even dimension check",
            "visual_style": "minimal",
            "motion_type": "gradient",
            "width": 1921,
            "height": 1080,
        },
    )
    assert bad_brief.status_code == 422

    # 7. Create valid Creative Brief
    brief_res = client.post(
        "/api/briefs",
        json={
            "idea_id": idea["id"],
            "title": "Soft Aurora 1080p Loop",
            "concept": "Organic slow-drifting teal and indigo gradient loop",
            "visual_style": "Minimal Ambient Abstract",
            "color_palette": ["#0F172A", "#14B8A6", "#6366F1"],
            "motion_type": "Fluid Gradient Drift",
            "duration_seconds": 10.0,
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "aspect_ratio": "16:9",
            "loop_required": True,
            "output_format": "mp4",
        },
    )
    assert brief_res.status_code == 201
    brief = brief_res.json()
    assert brief["idea_title"] == "Soft Aurora Gradient"
    assert brief["width"] == 1920

    # Idea should now be BRIEF_READY and Dashboard Overview should reflect real stats + activities!
    overview = client.get("/api/dashboard/overview").json()
    assert overview["stats"]["total_ideas"] == 1
    assert overview["stats"]["selected_ideas"] == 1
    assert len(overview["recent_activities"]) >= 4

