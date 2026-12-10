"""Pydantic response schemas for health checks."""

from datetime import datetime
from pydantic import BaseModel


class ToolAvailability(BaseModel):
    ffmpeg: bool
    ffprobe: bool
    node: bool
    npm: bool


class DatabaseHealth(BaseModel):
    status: str
    table_count: int
    tables: list[str]


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    database: DatabaseHealth
    tools: ToolAvailability
    timestamp: datetime

