"""Comprehensive integration tests for Phase 7: Marketplace Operations & Performance Tracking."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from app.models import ActivityLog, Asset, AssetVersion, Idea
from shared.enums import AssetState


@pytest.fixture()
def client_and_factory(tmp_path: Path):
    db_file = tmp_path / "test_phase7.db"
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


def _create_asset_version(
    session_factory,
    *,
    title: str = "Liquid Silk Loop",
    slug: str = "liquid-silk-loop",
    category: str = "abstract_background",
    version_number: int = 1,
    state: str = AssetState.APPROVED.value,
    existing_asset_id: str | None = None,
) -> tuple[str, str]:
    db = session_factory()
    try:
        if existing_asset_id:
            asset = db.get(Asset, existing_asset_id)
            assert asset is not None
            asset.current_version_number = version_number
        else:
            idea = Idea(title=title, niche="abstract", selected=True)
            db.add(idea)
            db.flush()
            asset = Asset(
                idea_id=idea.id,
                title=title,
                slug=slug,
                category=category,
                state=state,
                current_version_number=version_number,
            )
            db.add(asset)
            db.flush()

        version = AssetVersion(
            asset_id=asset.id,
            version_number=version_number,
            state=state,
            rendered_path=f"data/assets/rendered/{slug}_v{version_number:03d}.mp4",
        )
        db.add(version)
        db.commit()
        return asset.id, version.id
    finally:
        db.close()


def test_submission_rules_independence_and_transitions(client_and_factory) -> None:
    client, factory = client_and_factory

    # 1. Unapproved versions MUST be rejected (409)
    _, unapproved_v = _create_asset_version(
        factory,
        title="Draft Clip",
        slug="draft-clip",
        state=AssetState.NEEDS_REVIEW.value,
    )
    bad_sub = client.post(
        "/api/marketplace/submissions",
        json={"asset_version_id": unapproved_v, "marketplace": "ADOBE_STOCK"},
    )
    assert bad_sub.status_code == 409

    # 2. Approved version can be submitted independently to BOTH Adobe Stock and Pond5
    asset_id, approved_v1 = _create_asset_version(
        factory,
        title="Aurora Mesh",
        slug="aurora-mesh",
        state=AssetState.APPROVED.value,
    )
    as_res = client.post(
        "/api/marketplace/submissions",
        json={
            "asset_version_id": approved_v1,
            "marketplace": "ADOBE_STOCK",
            "marketplace_item_id": "AS-1001",
        },
    )
    assert as_res.status_code == 201
    as_sub = as_res.json()
    assert as_sub["submission_status"] == "READY"
    assert as_sub["marketplace"] == "ADOBE_STOCK"

    p5_res = client.post(
        "/api/marketplace/submissions",
        json={
            "asset_version_id": approved_v1,
            "marketplace": "POND5",
            "marketplace_item_id": "P5-2002",
        },
    )
    assert p5_res.status_code == 201
    p5_sub = p5_res.json()
    assert p5_sub["submission_status"] == "READY"
    assert p5_sub["marketplace"] == "POND5"

    # 3. Duplicate active submission for same (version, marketplace) -> 409
    dup_as = client.post(
        "/api/marketplace/submissions",
        json={"asset_version_id": approved_v1, "marketplace": "ADOBE_STOCK"},
    )
    assert dup_as.status_code == 409

    # 4. Valid lifecycle on Adobe Stock: READY -> SUBMITTED -> IN_REVIEW -> ACCEPTED
    assert (
        client.post(f"/api/marketplace/submissions/{as_sub['id']}/submit", json={}).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/marketplace/submissions/{as_sub['id']}",
            json={"submission_status": "IN_REVIEW"},
        ).status_code
        == 200
    )
    acc = client.post(f"/api/marketplace/submissions/{as_sub['id']}/accept", json={})
    assert acc.status_code == 200
    assert acc.json()["submission_status"] == "ACCEPTED"

    # Pond5 must still independently remain READY!
    p5_check = client.get(f"/api/marketplace/submissions/{p5_sub['id']}").json()
    assert p5_check["submission"]["submission_status"] == "READY"

    # 5. Accepted submission CANNOT be silently converted to rejected (409)
    bad_rej = client.post(
        f"/api/marketplace/submissions/{as_sub['id']}/reject",
        json={
            "rejection_reason": "Trying to reject accepted",
            "rejection_category": "OTHER",
        },
    )
    assert bad_rej.status_code == 409

    # 6. Pond5 submission: READY -> SUBMITTED -> REJECTED (requires reason)
    assert (
        client.post(f"/api/marketplace/submissions/{p5_sub['id']}/submit", json={}).status_code
        == 200
    )
    # Blank reason -> 422
    assert (
        client.post(
            f"/api/marketplace/submissions/{p5_sub['id']}/reject",
            json={"rejection_reason": " ", "rejection_category": "VISUAL_QUALITY"},
        ).status_code
        == 422
    )
    # Valid reason -> REJECTED
    p5_rej = client.post(
        f"/api/marketplace/submissions/{p5_sub['id']}/reject",
        json={
            "rejection_reason": "Banding visible in gradient shadow",
            "rejection_category": "VISUAL_QUALITY",
        },
    )
    assert p5_rej.status_code == 200
    assert p5_rej.json()["submission_status"] == "REJECTED"
    assert p5_rej.json()["rejection_category"] == "VISUAL_QUALITY"

    # Category correction preserves original rejection_reason
    cat_fix = client.patch(
        f"/api/marketplace/submissions/{p5_sub['id']}",
        json={"rejection_category": "TECHNICAL_QUALITY"},
    )
    assert cat_fix.status_code == 200
    assert cat_fix.json()["rejection_category"] == "TECHNICAL_QUALITY"
    assert cat_fix.json()["rejection_reason"] == "Banding visible in gradient shadow"

    # 7. New version v2 does NOT inherit v1's submissions!
    _, v2 = _create_asset_version(
        factory,
        title="Aurora Mesh",
        slug="aurora-mesh",
        version_number=2,
        state=AssetState.APPROVED.value,
        existing_asset_id=asset_id,
    )
    v2_sub = client.post(
        "/api/marketplace/submissions",
        json={"asset_version_id": v2, "marketplace": "ADOBE_STOCK"},
    )
    assert v2_sub.status_code == 201

    # 8. Activity logs recorded for marketplace submissions
    db = factory()
    try:
        logs = db.scalars(
            select(ActivityLog).where(ActivityLog.entity_type == "marketplace_submission")
        ).all()
        assert len(logs) >= 6
    finally:
        db.close()


def test_performance_history_currency_separation_and_analytics(client_and_factory) -> None:
    client, factory = client_and_factory

    _, v1 = _create_asset_version(
        factory,
        title="Neon Pulse",
        slug="neon-pulse",
        category="motion_video",
        state=AssetState.APPROVED.value,
    )
    as_sub = client.post(
        "/api/marketplace/submissions",
        json={"asset_version_id": v1, "marketplace": "ADOBE_STOCK"},
    ).json()
    p5_sub = client.post(
        "/api/marketplace/submissions",
        json={"asset_version_id": v1, "marketplace": "POND5"},
    ).json()

    client.post(f"/api/marketplace/submissions/{as_sub['id']}/submit", json={})
    client.post(f"/api/marketplace/submissions/{as_sub['id']}/accept", json={})

    client.post(f"/api/marketplace/submissions/{p5_sub['id']}/submit", json={})
    client.post(
        f"/api/marketplace/submissions/{p5_sub['id']}/reject",
        json={
            "rejection_reason": "Keywords too generic",
            "rejection_category": "METADATA_OR_KEYWORDS",
        },
    )

    # 1. Performance record for missing submission -> 404
    assert (
        client.post(
            "/api/marketplace/performance",
            json={
                "submission_id": "non-existent",
                "reporting_period": "2026-11",
                "downloads": 3,
                "revenue": "12.50",
                "currency": "USD",
            },
        ).status_code
        == 404
    )

    # 2. Create two historical reporting periods with DIFFERENT currencies (USD & EUR)
    p1 = client.post(
        "/api/marketplace/performance",
        json={
            "submission_id": as_sub["id"],
            "reporting_period": "2026-11",
            "downloads": 5,
            "revenue": "18.50",
            "currency": "USD",
        },
    )
    assert p1.status_code == 201

    p2 = client.post(
        "/api/marketplace/performance",
        json={
            "submission_id": as_sub["id"],
            "reporting_period": "2026-12",
            "downloads": 4,
            "revenue": "14.00",
            "currency": "EUR",
        },
    )
    assert p2.status_code == 201

    # Duplicate reporting period for same submission -> 409 Conflict
    dup_p = client.post(
        "/api/marketplace/performance",
        json={
            "submission_id": as_sub["id"],
            "reporting_period": "2026-12",
            "downloads": 1,
            "revenue": "2.00",
            "currency": "EUR",
        },
    )
    assert dup_p.status_code == 409

    # Explicit edit (PATCH) works
    p2_id = p2.json()["id"]
    upd = client.patch(
        f"/api/marketplace/performance/{p2_id}",
        json={"downloads": 6, "revenue": "21.00"},
    )
    assert upd.status_code == 200
    assert upd.json()["downloads"] == 6
    assert upd.json()["revenue"] == "21.00"

    # 3. Verify Analytics separates currencies strictly and computes exact rates
    ov = client.get("/api/marketplace/analytics/overview").json()
    assert ov["total_submissions"] == 2
    assert ov["accepted_submissions"] == 1
    assert ov["rejected_submissions"] == 1
    assert ov["acceptance_rate_percent"] == 50.0
    assert ov["rejection_rate_percent"] == 50.0
    assert ov["total_downloads"] == 11  # 5 + 6
    assert ov["revenue_by_currency"] == {"EUR": "21.00", "USD": "18.50"}
    assert ov["data_source"] == "manual_entry"
    assert "not verified" in ov["data_disclaimer"].lower()
    assert len(ov["trends_by_period"]) == 2
    assert len(ov["top_assets"]) == 1

    mp_cmp = client.get("/api/marketplace/analytics/marketplaces").json()
    assert len(mp_cmp["items"]) == 2

    cats = client.get("/api/marketplace/analytics/categories").json()
    assert len(cats["items"]) == 1
    assert cats["items"][0]["category"] == "motion_video"

    rejs = client.get("/api/marketplace/analytics/rejections").json()
    assert rejs["total_rejections"] == 1
    assert rejs["by_category"][0]["category"] == "METADATA_OR_KEYWORDS"
    assert rejs["by_category"][0]["percentage"] == 100.0

    # 4. Soft-delete preserves audit log and excludes record from active analytics
    del_res = client.delete(f"/api/marketplace/performance/{p2_id}")
    assert del_res.status_code == 200
    ov_after = client.get("/api/marketplace/analytics/overview").json()
    assert ov_after["total_downloads"] == 5
    assert ov_after["revenue_by_currency"] == {"USD": "18.50"}

