"""Unit tests for provider-independent AI research adapter."""

from services.research import (
    LocalHeuristicResearchProvider,
    OpenAICompatibleResearchProvider,
    RESEARCH_DISCLAIMER,
    ResearchQuery,
    get_research_provider,
)


def test_factory_defaults_to_local_heuristic_without_key() -> None:
    provider = get_research_provider("none", api_key=None)
    assert isinstance(provider, LocalHeuristicResearchProvider)

    # Even if provider is set to openai_compatible without key, safely fall back
    fallback = get_research_provider("openai_compatible", api_key=None)
    assert isinstance(fallback, LocalHeuristicResearchProvider)


def test_factory_returns_openai_compatible_when_key_present() -> None:
    provider = get_research_provider(
        "openai_compatible", api_key="test-key-not-real", model="gpt-4o-mini"
    )
    assert isinstance(provider, OpenAICompatibleResearchProvider)


def test_local_heuristic_generates_structured_non_sales_report() -> None:
    provider = LocalHeuristicResearchProvider()
    result = provider.generate(
        ResearchQuery(
            topic="Aurora Silk Gradient",
            niche="Corporate Backgrounds",
            target_marketplaces=["Adobe Stock", "Pond5"],
        )
    )
    assert result.provider == "local_heuristic"
    assert len(result.niche_suggestions) >= 3
    assert len(result.motion_concepts) >= 3
    assert len(result.suggested_keywords) >= 5
    assert "not sales data" in result.competition_observations.lower()
    assert result.disclaimer == RESEARCH_DISCLAIMER
    assert result.researched_at is not None

