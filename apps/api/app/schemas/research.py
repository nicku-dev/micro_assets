"""Pydantic schemas for Idea Research, Idea Library, and Creative Briefs."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from shared.enums import AssetState, PriorityLevel, ResearchMethod


# --- Ideas ---
class IdeaCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    category: str = Field(default="motion_video", min_length=2, max_length=100)
    niche: str = Field(min_length=2, max_length=150)
    description: str | None = None
    visual_references: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    research_notes: str | None = None
    priority: PriorityLevel = PriorityLevel.MEDIUM


class IdeaUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    niche: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    visual_references: list[str] | None = None
    keywords: list[str] | None = None
    research_notes: str | None = None
    status: AssetState | None = None
    priority: PriorityLevel | None = None
    selected: bool | None = None
    selection_notes: str | None = None


class IdeaResponse(BaseModel):
    id: str
    title: str
    category: str
    niche: str
    description: str | None
    visual_references: list[str]
    keywords: list[str]
    research_notes: str | None
    status: str
    priority: str
    selected: bool
    selection_notes: str | None
    brief_count: int = 0
    created_at: datetime
    updated_at: datetime


class IdeaListResponse(BaseModel):
    items: list[IdeaResponse]
    total: int
    page: int
    page_size: int


# --- Research Reports ---
class ManualResearchCreate(BaseModel):
    idea_id: str | None = None
    niche_suggestions: list[str] = Field(default_factory=list)
    motion_concepts: list[str] = Field(default_factory=list)
    suggested_keywords: list[str] = Field(default_factory=list)
    competition_observations: str | None = None
    commercial_use_cases: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)


class AIAssistResearchRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=255)
    niche: str | None = Field(default=None, max_length=150)
    idea_id: str | None = None
    target_marketplaces: list[str] = Field(
        default_factory=lambda: ["Adobe Stock", "Pond5"]
    )
    notes: str | None = None


class ResearchReportResponse(BaseModel):
    id: str
    idea_id: str | None
    method: str
    provider: str | None
    niche_suggestions: list[str]
    motion_concepts: list[str]
    suggested_keywords: list[str]
    competition_observations: str | None
    commercial_use_cases: list[str]
    sources: list[str]
    disclaimer: str
    researched_at: datetime | None
    created_at: datetime


class ProviderStatusResponse(BaseModel):
    provider_name: str
    ai_configured: bool
    mode_description: str


# --- Creative Briefs ---
class CreativeBriefCreate(BaseModel):
    idea_id: str
    template_id: str | None = None
    title: str = Field(min_length=2, max_length=255)
    concept: str = Field(min_length=4)
    visual_style: str = Field(min_length=2, max_length=150)
    color_palette: list[str] = Field(default_factory=list)
    motion_type: str = Field(min_length=2, max_length=100)
    duration_seconds: float = Field(default=10.0, gt=0, le=300)
    width: int = Field(default=1920, ge=320, le=7680)
    height: int = Field(default=1080, ge=240, le=4320)
    fps: int = Field(default=30, ge=12, le=120)
    aspect_ratio: str = Field(default="16:9", min_length=3, max_length=16)
    loop_required: bool = True
    output_format: str = Field(default="mp4", min_length=2, max_length=32)
    extra_params: dict[str, Any] | None = None

    @field_validator("width", "height")
    @classmethod
    def must_be_even(cls, value: int) -> int:
        if value % 2 != 0:
            raise ValueError("Width and height must be even numbers for H.264/yuv420p encoding.")
        return value


class CreativeBriefUpdate(BaseModel):
    template_id: str | None = None
    title: str | None = Field(default=None, min_length=2, max_length=255)
    concept: str | None = Field(default=None, min_length=4)
    visual_style: str | None = Field(default=None, min_length=2, max_length=150)
    color_palette: list[str] | None = None
    motion_type: str | None = Field(default=None, min_length=2, max_length=100)
    duration_seconds: float | None = Field(default=None, gt=0, le=300)
    width: int | None = Field(default=None, ge=320, le=7680)
    height: int | None = Field(default=None, ge=240, le=4320)
    fps: int | None = Field(default=None, ge=12, le=120)
    aspect_ratio: str | None = Field(default=None, min_length=3, max_length=16)
    loop_required: bool | None = None
    output_format: str | None = Field(default=None, min_length=2, max_length=32)
    extra_params: dict[str, Any] | None = None

    @field_validator("width", "height")
    @classmethod
    def must_be_even_if_set(cls, value: int | None) -> int | None:
        if value is not None and value % 2 != 0:
            raise ValueError("Width and height must be even numbers for H.264/yuv420p encoding.")
        return value


class CreativeBriefResponse(BaseModel):
    id: str
    idea_id: str
    idea_title: str | None = None
    template_id: str | None
    title: str
    concept: str
    visual_style: str
    color_palette: list[str]
    motion_type: str
    duration_seconds: float
    width: int
    height: int
    fps: int
    aspect_ratio: str
    loop_required: bool
    output_format: str
    extra_params: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class CreativeBriefListResponse(BaseModel):
    items: list[CreativeBriefResponse]
    total: int
    page: int
    page_size: int

