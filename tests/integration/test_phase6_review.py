"""Comprehensive integration tests for Phase 6: Review Center & Human Approval Workflow."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.config import PROJECT_ROOT
from app.database import Base, create_db_engine, get_db
from app.main import create_app
import app.models  # noqa: F401
from app.models import (
    ActivityLog,
    Asset,
    AssetMetadata,
    AssetVersion,
    CreativeBrief,
    Idea,
    QCReport,
    Review,
)
from shared.enums import AssetState, MetadataStatus, QCStatus


@pytest.fixture()
def client_and_factory(tmp_path: Path):
    db_file = tmp_path / "test_phase6.db"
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


def _seed_version(
    session_factory,
    *,
    title: str = "Aurora Loop",
    slug: str = "aurora-loop",
    version_number: int = 1,
    state: str = AssetState.NEEDS_REVIEW.value,
    qc_status: str = QCStatus.PASSED.value,
    include_metadata: bool = True,
    metadata_desc: str | None = "Clean seamless aurora abstract gradient background.",
    metadata_keywords: list[str] | None = None,
    existing_asset_id: str | None = None,
) -> tuple[str, str]:
    db = session_factory()
    try:
        if existing_asset_id:
            asset = db.get(Asset, existing_asset_id)
            assert asset is not None
            asset.current_version_number = version_number
            asset.state = state
        else:
            idea = Idea(title=title, niche="abstract backgrounds", selected=True)
            db.add(idea)
            db.flush()

            brief = CreativeBrief(
                idea_id=idea.id,
                title=f"{title} Brief",
                concept="Slow organic gradient loop",
                visual_style="Minimal Abstract",
                color_palette=["#0F172A", "#14B8A6"],
                motion_type="Fluid Drift",
                duration_seconds=10.0,
                width=1920,
                height=1080,
                fps=30,
            )
            db.add(brief)
            db.flush()

            asset = Asset(
                idea_id=idea.id,
                brief_id=brief.id,
                title=title,
                slug=slug,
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
            preview_path=f"data/assets/preview/{slug}_v{version_number:03d}_preview.mp4",
            thumbnail_path=f"data/thumbnails/{slug}_v{version_number:03d}.jpg",
        )
        db.add(version)
        db.flush()

        qc = QCReport(
            asset_version_id=version.id,
            technical_status=qc_status,
            visual_status="not_checked",
            file_exists=(qc_status == QCStatus.PASSED.value),
            file_readable=(qc_status == QCStatus.PASSED.value),
            duration_seconds=10.0,
            width=1920,
            height=1080,
            fps=30.0,
            codec="h264",
            container_format="mov,mp4",
            file_size_bytes=123456,
            has_audio_stream=False,
            preview_generated=True,
        )
        db.add(qc)

        if include_metadata:
            db.add(
                AssetMetadata(
                    asset_version_id=version.id,
                    status=MetadataStatus.DRAFT.value,
                    title=f"{title} Motion Loop",
                    description=metadata_desc,
                    keywords=(
                        metadata_keywords
                        if metadata_keywords is not None
                        else ["abstract", "gradient", "loop"]
                    ),
                    marketplace_metadata={
                        "adobe_stock": {"draft_title": f"{title} Adobe"},
                        "pond5": {"draft_title": f"{title} Pond5"},
                    },
                )
            )

        db.commit()
        return asset.id, version.id
    finally:
        db.close()


def test_review_queue_filtering_and_detail(client_and_factory) -> None:
    client, factory = client_and_factory
    _, v1 = _seed_version(factory, title="Aurora Wave", slug="aurora-wave")
    _, v2 = _seed_version(
        factory,
        title="Broken Clip",
        slug="broken-clip",
        state=AssetState.FAILED.value,
        qc_status=QCStatus.FAILED.value,
    )

    # Default queue returns NEEDS_REVIEW only
    res = client.get("/api/reviews/queue")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["items"][0]["version_id"] == v1

    # Filter ALL + search
    all_res = client.get("/api/reviews/queue?status=ALL&q=broken")
    assert all_res.status_code == 200
    assert all_res.json()["total"] == 1
    assert all_res.json()["items"][0]["version_id"] == v2

    # Review detail returns brief, QC, metadata, can_approve=True
    detail_res = client.get(f"/api/reviews/versions/{v1}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["can_approve"] is True
    assert detail["qc_report"]["technical_status"] == "passed"
    assert detail["qc_report"]["visual_status"] == "not_checked"
    assert detail["brief"]["width"] == 1920
    assert len(detail["version_history"]) == 1

    # 404 for unknown version
    assert client.get("/api/reviews/versions/nonexistent").status_code == 404


def test_approval_with_qc_passed_and_ready_to_upload_and_audit(client_and_factory) -> None:
    client, factory = client_and_factory
    asset_id, v1 = _seed_version(factory, title="Solar Glow", slug="solar-glow")

    # Create a tiny dummy rendered file so approved copy path is verified too
    rendered_file = PROJECT_ROOT / "data/assets/rendered/solar-glow_v001.mp4"
    rendered_file.parent.mkdir(parents=True, exist_ok=True)
    rendered_file.write_bytes(b"fake-mp4-bytes-for-copy-check")

    try:
        # Edit metadata before approval
        patch_meta = client.patch(
            f"/api/metadata/versions/{v1}",
            json={
                "title": "Solar Glow Seamless Gradient",
                "description": "Warm amber abstract loop for commercial video.",
                "keywords": ["solar", "glow", "abstract", "loop"],
            },
        )
        assert patch_meta.status_code == 200

        # Approve v1
        app_res = client.post(
            f"/api/reviews/versions/{v1}/approve",
            json={"notes": "Clean gradient and loop", "visual_qc_status": "passed"},
        )
        assert app_res.status_code == 200
        body = app_res.json()
        assert body["new_state"] == "APPROVED"
        assert body["review"]["decision"] == "approved"
        assert body["approved_path"] is not None

        approved_file = PROJECT_ROOT / body["approved_path"]
        assert approved_file.exists()
        assert rendered_file.exists()  # original rendered file preserved!

        # Re-approving an already approved version -> 409 Conflict
        dup_approve = client.post(
            f"/api/reviews/versions/{v1}/approve", json={"notes": "again"}
        )
        assert dup_approve.status_code == 409

        # Transition APPROVED -> READY_TO_UPLOAD succeeds
        ready_res = client.post(f"/api/reviews/versions/{v1}/ready-to-upload")
        assert ready_res.status_code == 200
        assert ready_res.json()["new_state"] == "READY_TO_UPLOAD"

        # New version v2 does NOT inherit v1 approval!
        _, v2 = _seed_version(
            factory,
            title="Solar Glow",
            slug="solar-glow",
            version_number=2,
            state=AssetState.NEEDS_REVIEW.value,
            existing_asset_id=asset_id,
        )
        v2_detail = client.get(f"/api/reviews/versions/{v2}").json()
        assert v2_detail["version_state"] == "NEEDS_REVIEW"
        assert v2_detail["reviews"] == []
        assert len(v2_detail["version_history"]) == 2

        # Audit records exist in reviews + activity_logs
        db = factory()
        try:
            reviews = db.scalars(select(Review).where(Review.asset_version_id == v1)).all()
            logs = db.scalars(
                select(ActivityLog).where(ActivityLog.entity_type == "review")
            ).all()
            assert len(reviews) == 1
            assert len(logs) >= 1
        finally:
            db.close()
    finally:
        rendered_file.unlink(missing_ok=True)
        (PROJECT_ROOT / "data/assets/approved/solar-glow_v001_approved.mp4").unlink(
            missing_ok=True
        )


def test_approval_blocked_when_qc_fails_or_metadata_invalid(client_and_factory) -> None:
    client, factory = client_and_factory

    # 1. Technical QC failed -> 409 Conflict
    _, v_bad_qc = _seed_version(
        factory,
        title="Bad QC Clip",
        slug="bad-qc-clip",
        state=AssetState.NEEDS_REVIEW.value,
        qc_status=QCStatus.FAILED.value,
    )
    res_qc = client.post(f"/api/reviews/versions/{v_bad_qc}/approve", json={})
    assert res_qc.status_code == 409
    assert "technical qc" in res_qc.json()["detail"].lower()

    # 2. Invalid metadata (empty description & empty keywords) -> 422
    _, v_bad_meta = _seed_version(
        factory,
        title="Bad Meta Clip",
        slug="bad-meta-clip",
        state=AssetState.NEEDS_REVIEW.value,
        qc_status=QCStatus.PASSED.value,
        metadata_desc="",
        metadata_keywords=[],
    )
    res_meta = client.post(f"/api/reviews/versions/{v_bad_meta}/approve", json={})
    assert res_meta.status_code == 422
    assert "metadata validation failed" in res_meta.json()["detail"].lower()


def test_reject_and_revision_require_notes_and_block_upload(client_and_factory) -> None:
    client, factory = client_and_factory

    _, v_rej = _seed_version(factory, title="Reject Candidate", slug="reject-candidate")

    # Reject without reason -> 422
    assert (
        client.post(f"/api/reviews/versions/{v_rej}/reject", json={"reason": "  "}).status_code
        == 422
    )

    # Reject with valid reason -> REJECTED
    rej_res = client.post(
        f"/api/reviews/versions/{v_rej}/reject",
        json={"reason": "Visible banding in dark gradient corners"},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["new_state"] == "REJECTED"

    # Rejected version CANNOT become READY_TO_UPLOAD -> 409
    ready_blocked = client.post(f"/api/reviews/versions/{v_rej}/ready-to-upload")
    assert ready_blocked.status_code == 409

    # Revision request without note -> 422
    _, v_rev = _seed_version(factory, title="Revise Candidate", slug="revise-candidate")
    assert (
        client.post(
            f"/api/reviews/versions/{v_rev}/request-revision", json={"notes": ""}
        ).status_code
        == 422
    )

    # Revision request with valid note -> REVISION_REQUIRED
    rev_res = client.post(
        f"/api/reviews/versions/{v_rev}/request-revision",
        json={"notes": "Slow down motion speed from 2 cycles to 1 cycle"},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["new_state"] == "REVISION_REQUIRED"

