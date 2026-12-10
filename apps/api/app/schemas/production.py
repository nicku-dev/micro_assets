"""Pydantic schemas for Template Library and Production Queue (Phase 4)."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from shared.enums import RenderEngine


class TemplateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=120)
    category: str = Field(default="abstract", min_length=2, max_length=64)
    engine: RenderEngine = RenderEngine.REMOTION
    entry_path: str = Field(min_length=2, max_length=500)
    description: str | None = None
    default_params: dict[str, Any] = Field(default_factory=dict)
    parameter_schema: dict[str, Any] = Field(default_factory=dict)


class TemplateUpdate(BaseModel):
    description: str | None = None
    default_params: dict[str, Any] | None = None
    parameter_schema: dict[str, Any] | None = None
    is_active: bool | None = None


class TemplateValidateRequest(BaseModel):
    config: dict[str, Any] = Field(default_factory=dict)


class TemplateValidateResponse(BaseModel):
    valid: bool
    errors: list[str]
    warnings: list[str]
    normalized_config: dict[str, Any]
    estimated_output: dict[str, Any]


class TemplatePresetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=400)
    config: dict[str, Any] = Field(default_factory=dict)


class TemplatePresetItem(BaseModel):
    id: str
    template_id: str
    name: str
    description: str | None = None
    config: dict[str, Any]
    created_at: str
    updated_at: str


class TemplatePreviewRequest(BaseModel):
    config: dict[str, Any] = Field(default_factory=dict)
    frame: int = Field(default=0, ge=0, le=3600)


class TemplatePreviewResponse(BaseModel):
    template_id: str
    composition_id: str
    preview_url: str
    frame: int
    estimated_output: dict[str, Any]


class TemplateResponse(BaseModel):
    id: str
    name: str
    slug: str
    category: str
    engine: str
    entry_path: str
    description: str | None
    default_params: dict[str, Any]
    parameter_schema: dict[str, Any]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductionJobCreate(BaseModel):
    brief_id: str
    template_id: str
    engine: RenderEngine | None = None
    width: int | None = Field(default=None, ge=320, le=7680)
    height: int | None = Field(default=None, ge=240, le=4320)
    fps: int | None = Field(default=None, ge=12, le=120)
    duration_seconds: float | None = Field(default=None, gt=0, le=300)
    colors: list[str] | None = None
    speed: int = Field(default=1, ge=1, le=5)
    seed: int = Field(default=42, ge=0, le=999999)
    softness: int = Field(default=68, ge=20, le=95)
    palette: str | None = None
    template_params: dict[str, Any] | None = None
    auto_start: bool = True

    @field_validator("width", "height")
    @classmethod
    def must_be_even_if_set(cls, value: int | None) -> int | None:
        if value is not None and value % 2 != 0:
            raise ValueError("Width and height must be even numbers.")
        return value


class ProductionJobResponse(BaseModel):
    id: str
    asset_id: str
    asset_title: str | None = None
    asset_version_id: str | None = None
    version_number: int | None = None
    rendered_path: str | None = None
    template_id: str | None = None
    template_name: str | None = None
    engine: str
    status: str
    progress: float
    parameters: dict[str, Any]
    retry_count: int
    max_retries: int
    log_path: str | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ProductionJobListResponse(BaseModel):
    items: list[ProductionJobResponse]
    total: int
    page: int
    page_size: int


class JobLogResponse(BaseModel):
    job_id: str
    log_path: str | None
    content: str

