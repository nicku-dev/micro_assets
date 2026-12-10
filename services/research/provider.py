"""Provider-independent AI research adapter interface and implementations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from typing import Any

import httpx

RESEARCH_DISCLAIMER = (
    "Research insights and AI-assisted suggestions are brainstorming aids only "
    "and must NOT be treated as verified marketplace sales data."
)


@dataclass
class ResearchQuery:
    topic: str
    niche: str | None = None
    target_marketplaces: list[str] = field(
        default_factory=lambda: ["Adobe Stock", "Pond5"]
    )
    notes: str | None = None


@dataclass
class ResearchSuggestion:
    provider: str
    niche_suggestions: list[str]
    motion_concepts: list[str]
    suggested_keywords: list[str]
    competition_observations: str
    commercial_use_cases: list[str]
    sources: list[str]
    disclaimer: str = RESEARCH_DISCLAIMER
    researched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ResearchProvider(ABC):
    """Abstract provider interface so any LLM or local engine can be plugged in."""

    name: str = "base"

    @abstractmethod
    def generate(self, query: ResearchQuery) -> ResearchSuggestion:
        """Generate structured motion stock research suggestions."""


class LocalHeuristicResearchProvider(ResearchProvider):
    """Offline, zero-credential deterministic research assistant for manual-first operation."""

    name = "local_heuristic"

    def generate(self, query: ResearchQuery) -> ResearchSuggestion:
        topic_clean = query.topic.strip()
        niche_clean = (query.niche or topic_clean).strip()
        topic_lower = topic_clean.lower()

        tokens = [
            w.strip(",.;:!?()[]{}")
            for w in f"{topic_lower} {niche_clean.lower()}".split()
            if len(w.strip(",.;:!?()[]{}")) > 2
        ]
        unique_tokens = list(dict.fromkeys(tokens))[:8]

        niche_suggestions = [
            f"{niche_clean} — Seamless Abstract Loops",
            f"{niche_clean} — Corporate Presentation Backgrounds",
            f"{niche_clean} — Minimalist Tech & SaaS Hero Motion",
            f"{niche_clean} — Ambient Vertical & Widescreen Backdrops",
        ]

        motion_concepts = [
            f"Slow organic multi-lobe gradient drift inspired by '{topic_clean}' (10s seamless loop, 30 fps)",
            f"Soft layered light-wave transitions with subtle depth parallax for '{topic_clean}' (clean copy space)",
            f"Minimalist geometric rhythm with smooth easing and restrained color harmony for '{niche_clean}'",
        ]

        base_keywords = [
            "abstract",
            "background",
            "seamless loop",
            "motion graphics",
            "minimal",
            "modern",
            "smooth",
            "gradient",
            "presentation",
            "commercial",
        ]
        suggested_keywords = list(dict.fromkeys(unique_tokens + base_keywords))[:15]

        marketplaces = ", ".join(query.target_marketplaces) or "Adobe Stock, Pond5"
        competition_observations = (
            f"Qualitative observation (not sales data): Generic high-speed visuals in '{niche_clean}' "
            f"are crowded on {marketplaces}. Calm, uncluttered loops with generous negative space for "
            "titles/UI overlays, clean 8-bit/10-bit gradient handling without banding, and true seamless "
            "looping tend to be more versatile for commercial editors."
        )

        commercial_use_cases = [
            "SaaS product launch hero backgrounds",
            "Corporate keynote & pitch deck slide loops",
            "YouTube / broadcast lower-third and intro backdrops",
            "Digital signage & event LED wall ambient visuals",
        ]

        return ResearchSuggestion(
            provider=self.name,
            niche_suggestions=niche_suggestions,
            motion_concepts=motion_concepts,
            suggested_keywords=suggested_keywords,
            competition_observations=competition_observations,
            commercial_use_cases=commercial_use_cases,
            sources=[
                "Local deterministic motion-stock heuristic (no external API key required)",
                f"Target marketplaces: {marketplaces}",
            ],
        )


class OpenAICompatibleResearchProvider(ResearchProvider):
    """Optional external LLM adapter using any OpenAI-compatible chat completions endpoint."""

    name = "openai_compatible"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(self, query: ResearchQuery) -> ResearchSuggestion:
        prompt = (
            "You are a commercial microstock motion-video research assistant. "
            "Return ONLY a JSON object with keys: "
            "niche_suggestions (list[str]), motion_concepts (list[str]), "
            "suggested_keywords (list[str]), competition_observations (str), "
            "commercial_use_cases (list[str]), sources (list[str]). "
            "Never fabricate sales figures or guarantee marketplace acceptance.\n"
            f"Topic: {query.topic}\n"
            f"Niche: {query.niche or 'general motion background'}\n"
            f"Target marketplaces: {', '.join(query.target_marketplaces)}\n"
            f"Notes: {query.notes or 'none'}"
        )

        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "system",
                        "content": "Return strictly valid JSON with commercial stock motion ideas.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.6,
            },
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        content = payload["choices"][0]["message"]["content"]
        parsed = json.loads(content)

        return ResearchSuggestion(
            provider=f"{self.name}:{self.model}",
            niche_suggestions=list(parsed.get("niche_suggestions", []))[:8],
            motion_concepts=list(parsed.get("motion_concepts", []))[:8],
            suggested_keywords=list(parsed.get("suggested_keywords", []))[:25],
            competition_observations=str(parsed.get("competition_observations", "")),
            commercial_use_cases=list(parsed.get("commercial_use_cases", []))[:8],
            sources=list(parsed.get("sources", [f"AI model: {self.model}"]))[:8],
        )


def get_research_provider(
    provider_name: str,
    api_key: str | None = None,
    model: str | None = None,
) -> ResearchProvider:
    """Factory returning the configured research provider without ever failing in manual mode."""
    normalized = (provider_name or "none").strip().lower()
    if normalized == "openai_compatible" and api_key:
        return OpenAICompatibleResearchProvider(
            api_key=api_key,
            model=model or "gpt-4o-mini",
        )
    return LocalHeuristicResearchProvider()

