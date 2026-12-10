"""Technical Quality Control (FFprobe) & preview/thumbnail generation (FFmpeg).

Technical QC is strictly separated from Visual QC. This module never claims
visual quality or seamless-loop validation automatically.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class TechnicalQCResult:
    technical_status: str  # "passed" | "failed"
    visual_status: str = "not_checked"
    file_exists: bool = False
    file_readable: bool = False
    duration_seconds: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    codec: str | None = None
    container_format: str | None = None
    file_size_bytes: int | None = None
    has_audio_stream: bool | None = None
    preview_generated: bool = False
    preview_path: str | None = None
    thumbnail_path: str | None = None
    checks_detail: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    checked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def _ensure_within_project(path: Path) -> Path:
    resolved = path.resolve()
    root_resolved = PROJECT_ROOT.resolve()
    if root_resolved not in resolved.parents and resolved != root_resolved:
        raise ValueError(f"Path escapes project directory: {resolved}")
    return resolved


def _parse_fps(rate_str: str | None) -> float | None:
    if not rate_str or rate_str in {"0/0", "N/A"}:
        return None
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        try:
            d = float(den)
            return round(float(num) / d, 3) if d != 0 else None
        except ValueError:
            return None
    try:
        return round(float(rate_str), 3)
    except ValueError:
        return None


def _generate_preview_and_thumbnail(
    *,
    video_path: Path,
    preview_out: Path,
    thumb_out: Path,
) -> tuple[bool, bool, list[str]]:
    """Generate a web-friendly low-res preview MP4 and JPEG thumbnail using FFmpeg."""
    warnings: list[str] = []
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        warnings.append("ffmpeg not found on PATH; preview and thumbnail generation skipped.")
        return False, False, warnings

    preview_out.parent.mkdir(parents=True, exist_ok=True)
    thumb_out.parent.mkdir(parents=True, exist_ok=True)

    preview_ok = False
    thumb_ok = False

    # 1. Low-res H.264 preview (max width 854, even height, faststart)
    preview_cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        "scale=min(854\\,iw):-2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "24",
        "-movflags",
        "+faststart",
        "-an",
        str(preview_out),
    ]
    proc = subprocess.run(
        preview_cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if proc.returncode == 0 and preview_out.exists() and preview_out.stat().st_size > 0:
        preview_ok = True
    else:
        warnings.append(f"Preview generation failed (exit {proc.returncode}).")

    # 2. First-frame JPEG thumbnail
    thumb_cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(video_path),
        "-vframes",
        "1",
        "-vf",
        "scale=min(640\\,iw):-2",
        "-q:v",
        "4",
        str(thumb_out),
    ]
    tproc = subprocess.run(
        thumb_cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    if tproc.returncode == 0 and thumb_out.exists() and thumb_out.stat().st_size > 0:
        thumb_ok = True
    else:
        warnings.append(f"Thumbnail generation failed (exit {tproc.returncode}).")

    return preview_ok, thumb_ok, warnings


def run_technical_qc(
    *,
    video_path: Path,
    slug: str,
    version_number: int,
    expected_width: int | None = None,
    expected_height: int | None = None,
    expected_fps: float | None = None,
    expected_duration: float | None = None,
) -> TechnicalQCResult:
    """Run real FFprobe technical checks and FFmpeg preview/thumbnail generation."""
    result = TechnicalQCResult(technical_status="failed", visual_status="not_checked")
    target = _ensure_within_project(video_path)

    # 1. Existence & non-empty
    if not target.exists() or not target.is_file():
        result.errors.append(f"Rendered file does not exist: {target.name}")
        result.checks_detail["file_exists"] = "failed"
        return result

    result.file_exists = True
    result.file_size_bytes = target.stat().st_size
    if result.file_size_bytes <= 0:
        result.errors.append("Rendered file is empty (0 bytes).")
        result.checks_detail["file_size"] = "failed"
        return result
    result.checks_detail["file_exists"] = "passed"

    # 2. FFprobe inspection
    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        result.errors.append("ffprobe executable not found on PATH.")
        result.checks_detail["ffprobe"] = "failed"
        return result

    probe_cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-print_format",
        "json",
        str(target),
    ]
    probe = subprocess.run(
        probe_cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if probe.returncode != 0:
        result.errors.append(f"ffprobe could not read file: {probe.stderr.strip()}")
        result.checks_detail["file_readable"] = "failed"
        return result

    try:
        data = json.loads(probe.stdout)
    except json.JSONDecodeError as exc:
        result.errors.append(f"Invalid ffprobe JSON output: {exc}")
        return result

    streams = data.get("streams", [])
    fmt = data.get("format", {})
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if video_stream is None:
        result.errors.append("No video stream detected in rendered file.")
        result.checks_detail["video_stream"] = "failed"
        return result

    result.file_readable = True
    result.checks_detail["file_readable"] = "passed"
    result.width = int(video_stream["width"]) if "width" in video_stream else None
    result.height = int(video_stream["height"]) if "height" in video_stream else None
    result.codec = video_stream.get("codec_name")
    result.container_format = fmt.get("format_name")
    result.has_audio_stream = audio_stream is not None
    result.fps = _parse_fps(video_stream.get("avg_frame_rate")) or _parse_fps(
        video_stream.get("r_frame_rate")
    )

    raw_dur = video_stream.get("duration") or fmt.get("duration")
    if raw_dur is not None:
        try:
            result.duration_seconds = round(float(raw_dur), 3)
        except ValueError:
            result.duration_seconds = None

    # 3. Validate against expected brief/job targets
    if expected_width is not None and result.width != expected_width:
        result.errors.append(
            f"Width mismatch: got {result.width}, expected {expected_width}."
        )
        result.checks_detail["resolution"] = "failed"
    elif expected_height is not None and result.height != expected_height:
        result.errors.append(
            f"Height mismatch: got {result.height}, expected {expected_height}."
        )
        result.checks_detail["resolution"] = "failed"
    else:
        result.checks_detail["resolution"] = "passed"

    if expected_fps is not None and result.fps is not None:
        if abs(result.fps - expected_fps) > 0.5:
            result.errors.append(
                f"FPS mismatch: got {result.fps}, expected {expected_fps}."
            )
            result.checks_detail["fps"] = "failed"
        else:
            result.checks_detail["fps"] = "passed"

    if expected_duration is not None and result.duration_seconds is not None:
        if abs(result.duration_seconds - expected_duration) > 0.5:
            result.errors.append(
                f"Duration mismatch: got {result.duration_seconds}s, expected {expected_duration}s."
            )
            result.checks_detail["duration"] = "failed"
        else:
            result.checks_detail["duration"] = "passed"

    if result.has_audio_stream:
        result.warnings.append(
            "Audio stream detected. Most stock motion backgrounds are delivered silent unless intended."
        )

    result.checks_detail["visual_qc"] = "not_checked (requires human review)"
    result.checks_detail["seamless_loop"] = "not_checked (requires human loop playback review)"

    # 4. Generate preview MP4 & JPEG thumbnail
    preview_file = _ensure_within_project(
        PROJECT_ROOT / "data" / "assets" / "preview" / f"{slug}_v{version_number:03d}_preview.mp4"
    )
    thumb_file = _ensure_within_project(
        PROJECT_ROOT / "data" / "thumbnails" / f"{slug}_v{version_number:03d}.jpg"
    )
    preview_ok, thumb_ok, gen_warnings = _generate_preview_and_thumbnail(
        video_path=target,
        preview_out=preview_file,
        thumb_out=thumb_file,
    )
    result.warnings.extend(gen_warnings)
    result.preview_generated = preview_ok
    if preview_ok:
        result.preview_path = preview_file.relative_to(PROJECT_ROOT).as_posix()
        result.checks_detail["preview_generation"] = "passed"
    else:
        result.checks_detail["preview_generation"] = "warning"

    if thumb_ok:
        result.thumbnail_path = thumb_file.relative_to(PROJECT_ROOT).as_posix()
        result.checks_detail["thumbnail_generation"] = "passed"

    result.technical_status = "passed" if len(result.errors) == 0 else "failed"
    return result

