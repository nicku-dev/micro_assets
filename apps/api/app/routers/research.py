"""REST API routers for Ideas, Research Reports, and Creative Briefs (Phase 3)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import (
    ActivityLog,
    CreativeBrief,
    Idea,
    IdeaKeyword,
    Keyword,
    ResearchReport,
    Template,
)
from app.schemas.research import (
    AIAssistResearchRequest,
    CreativeBriefCreate,
    CreativeBriefListResponse,
    CreativeBriefResponse,
    CreativeBriefUpdate,
    IdeaCreate,
    IdeaListResponse,
    IdeaResponse,
    IdeaUpdate,
    ManualResearchCreate,
    ProviderStatusResponse,
    ResearchReportResponse,
)
from services.research import RESEARCH_DISCLAIMER, ResearchQuery, get_research_provider
from shared.enums import AssetState, ResearchMethod

router = APIRouter(prefix="/api", tags=["research"])


def _record_activity(
    db: Session,
    entity_type: str,
    entity_id: str | None,
    action: str,
    summary: str,
    details: dict | None = None,
    actor: str = "creative_director",
) -> None:
    db.add(
        ActivityLog(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            summary=summary,
            details=details,
            actor=actor,
        )
    )


def _sync_idea_keywords(db: Session, idea: Idea, raw_keywords: list[str]) -> list[str]:
    normalized = list(
        dict.fromkeys(k.strip().lower() for k in raw_keywords if k and k.strip())
    )
    # Remove existing links
    existing_links = db.scalars(
        select(IdeaKeyword).where(IdeaKeyword.idea_id == idea.id)
    ).all()
    for link in existing_links:
        db.delete(link)
    db.flush()

    for term in normalized:
        kw = db.scalar(select(Keyword).where(Keyword.term == term))
        if kw is None:
            kw = Keyword(term=term)
            db.add(kw)
            db.flush()
        db.add(IdeaKeyword(idea_id=idea.id, keyword_id=kw.id))

    return normalized


def _idea_to_response(db: Session, idea: Idea) -> IdeaResponse:
    terms = db.scalars(
        select(Keyword.term)
        .join(IdeaKeyword, IdeaKeyword.keyword_id == Keyword.id)
        .where(IdeaKeyword.idea_id == idea.id)
        .order_by(Keyword.term.asc())
    ).all()
    brief_count = (
        db.scalar(
            select(func.count())
            .select_from(CreativeBrief)
            .where(CreativeBrief.idea_id == idea.id)
        )
        or 0
    )
    return IdeaResponse(
        id=idea.id,
        title=idea.title,
        category=idea.category,
        niche=idea.niche,
        description=idea.description,
        visual_references=list(idea.visual_references or []),
        keywords=list(terms),
        research_notes=idea.research_notes,
        status=idea.status,
        priority=idea.priority,
        selected=idea.selected,
        selection_notes=idea.selection_notes,
        brief_count=brief_count,
        created_at=idea.created_at,
        updated_at=idea.updated_at,
    )


def _report_to_response(report: ResearchReport) -> ResearchReportResponse:
    return ResearchReportResponse(
        id=report.id,
        idea_id=report.idea_id,
        method=report.method,
        provider=report.provider,
        niche_suggestions=list(report.niche_suggestions or []),
        motion_concepts=list(report.motion_concepts or []),
        suggested_keywords=list(report.suggested_keywords or []),
        competition_observations=report.competition_observations,
        commercial_use_cases=list(report.commercial_use_cases or []),
        sources=list(report.sources or []),
        disclaimer=report.disclaimer,
        researched_at=report.researched_at,
        created_at=report.created_at,
    )


def _brief_to_response(db: Session, brief: CreativeBrief) -> CreativeBriefResponse:
    idea = db.get(Idea, brief.idea_id)
    palette = brief.color_palette if isinstance(brief.color_palette, list) else []
    return CreativeBriefResponse(
        id=brief.id,
        idea_id=brief.idea_id,
        idea_title=idea.title if idea else None,
        template_id=brief.template_id,
        title=brief.title,
        concept=brief.concept,
        visual_style=brief.visual_style,
        color_palette=palette,
        motion_type=brief.motion_type,
        duration_seconds=brief.duration_seconds,
        width=brief.width,
        height=brief.height,
        fps=brief.fps,
        aspect_ratio=brief.aspect_ratio,
        loop_required=brief.loop_required,
        output_format=brief.output_format,
        extra_params=brief.extra_params,
        created_at=brief.created_at,
        updated_at=brief.updated_at,
    )


# ==================== IDEAS ====================


@router.get("/ideas", response_model=IdeaListResponse)
def list_ideas(
    q: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    selected: bool | None = Query(default=None),
    niche: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> IdeaListResponse:
    stmt = select(Idea)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Idea.title.ilike(pattern),
                Idea.niche.ilike(pattern),
                Idea.description.ilike(pattern),
                Idea.research_notes.ilike(pattern),
            )
        )
    if status_filter:
        stmt = stmt.where(Idea.status == status_filter)
    if priority:
        stmt = stmt.where(Idea.priority == priority)
    if selected is not None:
        stmt = stmt.where(Idea.selected.is_(selected))
    if niche and niche.strip():
        stmt = stmt.where(Idea.niche.ilike(f"%{niche.strip()}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(Idea.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return IdeaListResponse(
        items=[_idea_to_response(db, idea) for idea in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/ideas", response_model=IdeaResponse, status_code=status.HTTP_201_CREATED)
def create_idea(payload: IdeaCreate, db: Session = Depends(get_db)) -> IdeaResponse:
    idea = Idea(
        title=payload.title.strip(),
        category=payload.category.strip(),
        niche=payload.niche.strip(),
        description=payload.description.strip() if payload.description else None,
        visual_references=[ref.strip() for ref in payload.visual_references if ref.strip()],
        research_notes=payload.research_notes.strip() if payload.research_notes else None,
        priority=payload.priority.value,
        status=AssetState.IDEA.value,
        selected=False,
    )
    db.add(idea)
    db.flush()

    synced_keywords = _sync_idea_keywords(db, idea, payload.keywords)
    _record_activity(
        db,
        entity_type="idea",
        entity_id=idea.id,
        action="created",
        summary=f"Created idea '{idea.title}' in niche '{idea.niche}'",
        details={"keywords": synced_keywords, "priority": idea.priority},
    )
    db.commit()
    db.refresh(idea)
    return _idea_to_response(db, idea)


@router.get("/ideas/{idea_id}", response_model=IdeaResponse)
def get_idea(idea_id: str, db: Session = Depends(get_db)) -> IdeaResponse:
    idea = db.get(Idea, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    return _idea_to_response(db, idea)


@router.patch("/ideas/{idea_id}", response_model=IdeaResponse)
def update_idea(
    idea_id: str, payload: IdeaUpdate, db: Session = Depends(get_db)
) -> IdeaResponse:
    idea = db.get(Idea, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")

    if payload.title is not None:
        idea.title = payload.title.strip()
    if payload.category is not None:
        idea.category = payload.category.strip()
    if payload.niche is not None:
        idea.niche = payload.niche.strip()
    if payload.description is not None:
        idea.description = payload.description.strip() or None
    if payload.visual_references is not None:
        idea.visual_references = [r.strip() for r in payload.visual_references if r.strip()]
    if payload.research_notes is not None:
        idea.research_notes = payload.research_notes.strip() or None
    if payload.priority is not None:
        idea.priority = payload.priority.value
    if payload.selection_notes is not None:
        idea.selection_notes = payload.selection_notes.strip() or None

    if payload.selected is not None:
        idea.selected = payload.selected
        if payload.selected and idea.status in {
            AssetState.IDEA.value,
            AssetState.RESEARCHED.value,
        }:
            idea.status = AssetState.SELECTED.value
        elif not payload.selected and idea.status == AssetState.SELECTED.value:
            idea.status = AssetState.RESEARCHED.value

    if payload.status is not None:
        idea.status = payload.status.value

    if payload.keywords is not None:
        _sync_idea_keywords(db, idea, payload.keywords)

    _record_activity(
        db,
        entity_type="idea",
        entity_id=idea.id,
        action="updated",
        summary=f"Updated idea '{idea.title}' (status: {idea.status}, selected: {idea.selected})",
        details={"status": idea.status, "selected": idea.selected, "priority": idea.priority},
    )
    db.commit()
    db.refresh(idea)
    return _idea_to_response(db, idea)


# ==================== RESEARCH REPORTS ====================


@router.get("/research/provider-status", response_model=ProviderStatusResponse)
def get_provider_status() -> ProviderStatusResponse:
    provider = get_research_provider(
        settings.ai_provider, settings.ai_api_key, settings.ai_model
    )
    ai_configured = provider.name != "local_heuristic"
    mode_description = (
        f"External AI provider active ({provider.name})."
        if ai_configured
        else "Manual & local heuristic mode active (no external AI API key required)."
    )
    return ProviderStatusResponse(
        provider_name=provider.name,
        ai_configured=ai_configured,
        mode_description=mode_description,
    )


@router.get("/research/reports", response_model=list[ResearchReportResponse])
def list_research_reports(
    idea_id: str | None = Query(default=None),
    method: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ResearchReportResponse]:
    stmt = select(ResearchReport)
    if idea_id:
        stmt = stmt.where(ResearchReport.idea_id == idea_id)
    if method:
        stmt = stmt.where(ResearchReport.method == method)
    rows = db.scalars(stmt.order_by(ResearchReport.created_at.desc()).limit(limit)).all()
    return [_report_to_response(r) for r in rows]


@router.post(
    "/research/manual",
    response_model=ResearchReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_manual_research(
    payload: ManualResearchCreate, db: Session = Depends(get_db)
) -> ResearchReportResponse:
    if payload.idea_id and db.get(Idea, payload.idea_id) is None:
        raise HTTPException(status_code=404, detail="Linked idea not found")

    report = ResearchReport(
        idea_id=payload.idea_id,
        method=ResearchMethod.MANUAL.value,
        provider="manual",
        niche_suggestions=[s.strip() for s in payload.niche_suggestions if s.strip()],
        motion_concepts=[s.strip() for s in payload.motion_concepts if s.strip()],
        suggested_keywords=[s.strip().lower() for s in payload.suggested_keywords if s.strip()],
        competition_observations=payload.competition_observations,
        commercial_use_cases=[s.strip() for s in payload.commercial_use_cases if s.strip()],
        sources=[s.strip() for s in payload.sources if s.strip()],
        disclaimer=RESEARCH_DISCLAIMER,
        researched_at=datetime.now(timezone.utc),
    )
    db.add(report)
    db.flush()

    if payload.idea_id:
        idea = db.get(Idea, payload.idea_id)
        if idea and idea.status == AssetState.IDEA.value:
            idea.status = AssetState.RESEARCHED.value

    _record_activity(
        db,
        entity_type="research_report",
        entity_id=report.id,
        action="created",
        summary="Recorded manual research report",
        details={"idea_id": payload.idea_id},
    )
    db.commit()
    db.refresh(report)
    return _report_to_response(report)


@router.post(
    "/research/ai-assist",
    response_model=ResearchReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def run_ai_assisted_research(
    payload: AIAssistResearchRequest, db: Session = Depends(get_db)
) -> ResearchReportResponse:
    if payload.idea_id and db.get(Idea, payload.idea_id) is None:
        raise HTTPException(status_code=404, detail="Linked idea not found")

    provider = get_research_provider(
        settings.ai_provider, settings.ai_api_key, settings.ai_model
    )
    try:
        suggestion = provider.generate(
            ResearchQuery(
                topic=payload.topic,
                niche=payload.niche,
                target_marketplaces=payload.target_marketplaces,
                notes=payload.notes,
            )
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Research provider failed: {exc}",
        ) from exc

    report = ResearchReport(
        idea_id=payload.idea_id,
        method=ResearchMethod.AI_ASSISTED.value,
        provider=suggestion.provider,
        niche_suggestions=suggestion.niche_suggestions,
        motion_concepts=suggestion.motion_concepts,
        suggested_keywords=suggestion.suggested_keywords,
        competition_observations=suggestion.competition_observations,
        commercial_use_cases=suggestion.commercial_use_cases,
        sources=suggestion.sources,
        disclaimer=suggestion.disclaimer,
        researched_at=suggestion.researched_at,
    )
    db.add(report)
    db.flush()

    if payload.idea_id:
        idea = db.get(Idea, payload.idea_id)
        if idea and idea.status == AssetState.IDEA.value:
            idea.status = AssetState.RESEARCHED.value

    _record_activity(
        db,
        entity_type="research_report",
        entity_id=report.id,
        action="generated",
        summary=f"Generated AI-assisted research for '{payload.topic}' via {suggestion.provider}",
        details={"provider": suggestion.provider, "idea_id": payload.idea_id},
    )
    db.commit()
    db.refresh(report)
    return _report_to_response(report)


# ==================== CREATIVE BRIEFS ====================


@router.get("/briefs", response_model=CreativeBriefListResponse)
def list_briefs(
    q: str | None = Query(default=None),
    idea_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> CreativeBriefListResponse:
    stmt = select(CreativeBrief)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                CreativeBrief.title.ilike(pattern),
                CreativeBrief.concept.ilike(pattern),
                CreativeBrief.visual_style.ilike(pattern),
                CreativeBrief.motion_type.ilike(pattern),
            )
        )
    if idea_id:
        stmt = stmt.where(CreativeBrief.idea_id == idea_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(CreativeBrief.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return CreativeBriefListResponse(
        items=[_brief_to_response(db, b) for b in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/briefs", response_model=CreativeBriefResponse, status_code=status.HTTP_201_CREATED
)
def create_brief(
    payload: CreativeBriefCreate, db: Session = Depends(get_db)
) -> CreativeBriefResponse:
    idea = db.get(Idea, payload.idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    if payload.template_id and db.get(Template, payload.template_id) is None:
        raise HTTPException(status_code=404, detail="Template not found")

    brief = CreativeBrief(
        idea_id=payload.idea_id,
        template_id=payload.template_id,
        title=payload.title.strip(),
        concept=payload.concept.strip(),
        visual_style=payload.visual_style.strip(),
        color_palette=[c.strip() for c in payload.color_palette if c.strip()],
        motion_type=payload.motion_type.strip(),
        duration_seconds=payload.duration_seconds,
        width=payload.width,
        height=payload.height,
        fps=payload.fps,
        aspect_ratio=payload.aspect_ratio.strip(),
        loop_required=payload.loop_required,
        output_format=payload.output_format.strip().lower(),
        extra_params=payload.extra_params,
    )
    db.add(brief)
    db.flush()

    idea.selected = True
    idea.status = AssetState.BRIEF_READY.value

    _record_activity(
        db,
        entity_type="creative_brief",
        entity_id=brief.id,
        action="created",
        summary=f"Created creative brief '{brief.title}' ({brief.width}x{brief.height} @ {brief.fps}fps)",
        details={"idea_id": idea.id, "duration_seconds": brief.duration_seconds},
    )
    db.commit()
    db.refresh(brief)
    return _brief_to_response(db, brief)


@router.patch("/briefs/{brief_id}", response_model=CreativeBriefResponse)
def update_brief(
    brief_id: str, payload: CreativeBriefUpdate, db: Session = Depends(get_db)
) -> CreativeBriefResponse:
    brief = db.get(CreativeBrief, brief_id)
    if brief is None:
        raise HTTPException(status_code=404, detail="Creative brief not found")

    update_data = payload.model_dump(exclude_unset=True)
    if "template_id" in update_data and update_data["template_id"]:
        if db.get(Template, update_data["template_id"]) is None:
            raise HTTPException(status_code=404, detail="Template not found")

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(brief, field, value)

    _record_activity(
        db,
        entity_type="creative_brief",
        entity_id=brief.id,
        action="updated",
        summary=f"Updated creative brief '{brief.title}'",
    )
    db.commit()
    db.refresh(brief)
    return _brief_to_response(db, brief)

