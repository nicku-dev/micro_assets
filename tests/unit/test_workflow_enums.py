"""Unit tests for the canonical asset workflow state machine."""

from shared.enums import AssetState, can_transition


def test_valid_primary_pipeline_transitions() -> None:
    chain = [
        AssetState.IDEA,
        AssetState.RESEARCHED,
        AssetState.SELECTED,
        AssetState.BRIEF_READY,
        AssetState.QUEUED,
        AssetState.GENERATING,
        AssetState.QC,
        AssetState.NEEDS_REVIEW,
        AssetState.APPROVED,
        AssetState.READY_TO_UPLOAD,
        AssetState.UPLOADED,
    ]
    for current, nxt in zip(chain, chain[1:]):
        assert can_transition(current, nxt) is True


def test_disallowed_shortcuts() -> None:
    # Cannot approve directly from IDEA or GENERATING without QC and NEEDS_REVIEW
    assert can_transition(AssetState.IDEA, AssetState.APPROVED) is False
    assert can_transition(AssetState.GENERATING, AssetState.APPROVED) is False
    # Rejected asset cannot go straight to READY_TO_UPLOAD or UPLOADED
    assert can_transition(AssetState.REJECTED, AssetState.READY_TO_UPLOAD) is False
    assert can_transition(AssetState.REJECTED, AssetState.UPLOADED) is False
    # Archived is terminal
    assert can_transition(AssetState.ARCHIVED, AssetState.IDEA) is False

