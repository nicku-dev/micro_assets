"""Cross-platform online SQLite backup utility with integrity verification."""

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "database" / "microstock.db"
DEFAULT_BACKUP_DIR = PROJECT_ROOT / "data" / "backups"


def backup_sqlite_database(
    db_path: Path = DEFAULT_DB_PATH,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
) -> tuple[Path, int, str]:
    """Perform a safe SQLite online backup and verify integrity.

    Returns (backup_file_path, size_bytes, integrity_result).
    """
    src = db_path.resolve()
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"SQLite database not found: {src}")

    dest_dir = backup_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = dest_dir / f"microstock_{timestamp}.db"
    counter = 2
    while dest.exists():
        dest = dest_dir / f"microstock_{timestamp}_{counter}.db"
        counter += 1

    src_conn = sqlite3.connect(str(src))
    dest_conn = sqlite3.connect(str(dest))
    try:
        src_conn.backup(dest_conn)
        check = dest_conn.execute("PRAGMA integrity_check;").fetchone()
        integrity = str(check[0]) if check else "unknown"
        if integrity.lower() != "ok":
            raise RuntimeError(f"Backup integrity check failed: {integrity}")
    finally:
        dest_conn.close()
        src_conn.close()

    return dest, dest.stat().st_size, integrity


def main() -> int:
    try:
        dest, size, integrity = backup_sqlite_database()
        rel = dest.relative_to(PROJECT_ROOT).as_posix()
        print(f"Backup created: {rel} ({size} bytes, integrity={integrity})")
        return 0
    except Exception as exc:
        print(f"Backup failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

