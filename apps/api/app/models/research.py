"""Research & ideation models: ideas, research_reports, keywords, idea_keywords, creative_briefs."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from shared.enums import AssetState, PriorityLevel, ResearchMethod


class Idea(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "ideas"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="motion_video")
    niche: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    visual_references: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    research_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=AssetState.IDEA.value, index=True
    )
    priority: Mapped[str] = mapped_column(
        String(16), nullable=False, default=PriorityLevel.MEDIUM.value, index=True
    )
    selected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    selection_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    research_reports: Mapped[list["ResearchReport"]] = relationship(
        back_populates="idea", cascade="all, delete-orphan"
    )
    idea_keywords: Mapped[list["IdeaKeyword"]] = relationship(
        back_populates="idea", cascade="all, delete-orphan"
    )
    creative_briefs: Mapped[list["CreativeBrief"]] = relationship(back_populates="idea")


class ResearchReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "research_reports"

    idea_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    method: Mapped[str] = mapped_column(
        String(32), nullable=False, default=ResearchMethod.MANUAL.value, index=True
    )
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    niche_suggestions: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    motion_concepts: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    suggested_keywords: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    competition_observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    commercial_use_cases: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    sources: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    disclaimer: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="Research notes and AI recommendations are not verified marketplace sales data.",
    )
    researched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    idea: Mapped[Idea | None] = relationship(back_populates="research_reports")


class Keyword(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "keywords"

    term: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)

    idea_links: Mapped[list["IdeaKeyword"]] = relationship(
        back_populates="keyword", cascade="all, delete-orphan"
    )


class IdeaKeyword(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "idea_keywords"
    __table_args__ = (
        UniqueConstraint("idea_id", "keyword_id", name="uq_idea_keyword"),
        Index("ix_idea_keywords_idea_id", "idea_id"),
        Index("ix_idea_keywords_keyword_id", "keyword_id"),
    )

    idea_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False
    )
    keyword_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False
    )
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    idea: Mapped[Idea] = relationship(back_populates="idea_keywords")
    keyword: Mapped[Keyword] = relationship(back_populates="idea_links")


class CreativeBrief(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "creative_briefs"

    idea_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    template_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("templates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    concept: Mapped[str] = mapped_column(Text, nullable=False)
    visual_style: Mapped[str] = mapped_column(String(150), nullable=False)
    color_palette: Mapped[list[str] | dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    motion_type: Mapped[str] = mapped_column(String(100), nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    width: Mapped[int] = mapped_column(Integer, nullable=False, default=1920)
    height: Mapped[int] = mapped_column(Integer, nullable=False, default=1080)
    fps: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    aspect_ratio: Mapped[str] = mapped_column(String(16), nullable=False, default="16:9")
    loop_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    output_format: Mapped[str] = mapped_column(String(32), nullable=False, default="mp4")
    extra_params: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    idea: Mapped[Idea] = relationship(back_populates="creative_briefs")

