"""System operations router: local SQLite online backups."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT, settings
from app.database import get_db
from app.models import ActivityLog
from scripts.backup_db import backup_sqlite_database

router = APIRouter(prefix="/api/system", tags=["system"])


class BackupInfo(BaseModel):
    filename: str
    relative_path: str
    size_bytes: int
    created_at: datetime
    integrity: str | None = None


def _resolve_sqlite_file() -> Path:
    url = settings.resolved_database_url
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        raise HTTPException(
            status_code=400, detail="Database backup only supports local SQLite URLs."
        )
    return Path(url[len(prefix) :]).resolve()


@router.get("/backups", response_model=list[BackupInfo])
def list_database_backups() -> list[BackupInfo]:
    backup_dir = PROJECT_ROOT / "data" / "backups"
    if not backup_dir.exists():
        return []
    files = sorted(backup_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [
        BackupInfo(
            filename=f.name,
            relative_path=f.relative_to(PROJECT_ROOT).as_posix(),
            size_bytes=f.stat().st_size,
            created_at=datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc),
        )
        for f in files[:30]
    ]


@router.post("/backup", response_model=BackupInfo)
def create_database_backup(db: Session = Depends(get_db)) -> BackupInfo:
    db_file = _resolve_sqlite_file()
    try:
        dest, size, integrity = backup_sqlite_database(
            db_path=db_file, backup_dir=PROJECT_ROOT / "data" / "backups"
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database backup failed: {exc}") from exc

    rel = dest.relative_to(PROJECT_ROOT).as_posix()
    db.add(
        ActivityLog(
            entity_type="system",
            entity_id=None,
            action="backup",
            summary=f"Created verified SQLite backup: {dest.name} ({size} bytes)",
            details={"path": rel, "integrity": integrity},
            actor="creative_director",
        )
    )
    db.commit()

    return BackupInfo(
        filename=dest.name,
        relative_path=rel,
        size_bytes=size,
        created_at=datetime.now(timezone.utc),
        integrity=integrity,
    )

