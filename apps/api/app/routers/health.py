"""Health check router."""

from datetime import datetime, timezone
import shutil

from fastapi import APIRouter, Depends
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas.health import DatabaseHealth, HealthResponse, ToolAvailability

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    db_status = "connected"
    tables: list[str] = []
    try:
        db.execute(text("SELECT 1"))
        inspector = inspect(db.get_bind())
        tables = sorted(t for t in inspector.get_table_names() if t != "alembic_version")
    except Exception:
        db_status = "error"

    tools = ToolAvailability(
        ffmpeg=shutil.which("ffmpeg") is not None,
        ffprobe=shutil.which("ffprobe") is not None,
        node=shutil.which("node") is not None,
        npm=shutil.which("npm") is not None,
    )

    overall_status = "healthy" if db_status == "connected" else "degraded"

    return HealthResponse(
        status=overall_status,
        app_name=settings.app_name,
        version="0.2.0",
        environment=settings.app_env,
        database=DatabaseHealth(
            status=db_status,
            table_count=len(tables),
            tables=tables,
        ),
        tools=tools,
        timestamp=datetime.now(timezone.utc),
    )

