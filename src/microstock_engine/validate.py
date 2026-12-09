"""Output video validation with transparent reporting of unavailable checks."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

from .config import RenderProfile, resolve_unique_path
from .metadata import MANUAL_REVIEW_CHECKLIST


@dataclass(frozen=True)
class CheckItem:
    name: str
    status: str  # "PASS", "FAIL", "WARN", "NOT_CHECKED"
    detail: str


@dataclass(frozen=True)
class ValidationReport:
    video_path: Path
    probe_backend: str
    overall_status: str  # "PASS", "PASS_WITH_WARNINGS", "FAIL", "INCOMPLETE"
    generated_at_utc: str
    checks: list[CheckItem]
    probed_properties: dict[str, Any]
    manual_review_checklist: list[str]
    disclaimer: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "video_path": str(self.video_path),
            "probe_backend": self.probe_backend,
            "overall_status": self.overall_status,
            "generated_at_utc": self.generated_at_utc,
            "checks": [asdict(c) for c in self.checks],
            "probed_properties": self.probed_properties,
            "manual_review_checklist": self.manual_review_checklist,
            "disclaimer": self.disclaimer,
        }


def _probe_with_pyav(video_path: Path) -> dict[str, Any]:
    import av
    import numpy as np

    container = av.open(str(video_path), mode="r")
    try:
        video_streams = [s for s in container.streams if s.type == "video"]
        if not video_streams:
            raise RuntimeError("No video stream found inside the MP4 file.")
        stream = video_streams[0]
        width = stream.width
        height = stream.height
        codec_name = stream.codec_context.name
        pix_fmt = stream.pix_fmt
        avg_rate = float(stream.average_rate) if stream.average_rate else None
        container_duration = (container.duration / 1_000_000.0) if container.duration else None

        frame_count = 0
        first_rgb = None
        last_rgb = None
        for frame in container.decode(video=0):
            if frame_count == 0:
                first_rgb = frame.to_ndarray(format="rgb24")
            last_rgb = frame.to_ndarray(format="rgb24")
            frame_count += 1

        seam_diff = None
        if first_rgb is not None and last_rgb is not None and frame_count >= 2:
            seam_diff = float(np.mean(np.abs(first_rgb.astype(np.float32) - last_rgb.astype(np.float32))))

        computed_duration = (frame_count / avg_rate) if (avg_rate and frame_count > 0) else container_duration

        return {
            "width": width,
            "height": height,
            "codec": codec_name,
            "pixel_format": pix_fmt,
            "fps": round(avg_rate, 4) if avg_rate else None,
            "frame_count": frame_count,
            "duration_seconds": round(computed_duration, 4) if computed_duration is not None else None,
            "decoded_seam_mean_abs_diff": round(seam_diff, 4) if seam_diff is not None else None,
        }
    finally:
        container.close()


def _probe_with_ffprobe(video_path: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-count_frames",
        "-show_entries",
        "stream=width,height,codec_name,pix_fmt,avg_frame_rate,nb_read_frames,duration",
        "-of",
        "json",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"ffprobe exited with code {proc.returncode}")
    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    if not streams:
        raise RuntimeError("ffprobe found no video stream.")
    s = streams[0]

    fps = None
    rate_str = s.get("avg_frame_rate", "")
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        if float(den) != 0:
            fps = round(float(num) / float(den), 4)

    frame_count = int(s["nb_read_frames"]) if s.get("nb_read_frames") else None
    duration = float(s["duration"]) if s.get("duration") else None

    return {
        "width": int(s["width"]) if s.get("width") is not None else None,
        "height": int(s["height"]) if s.get("height") is not None else None,
        "codec": s.get("codec_name"),
        "pixel_format": s.get("pix_fmt"),
        "fps": fps,
        "frame_count": frame_count,
        "duration_seconds": round(duration, 4) if duration is not None else None,
        "decoded_seam_mean_abs_diff": None,
    }


def validate_video(
    video_path: Path,
    expected: RenderProfile | None = None,
) -> ValidationReport:
    """Validate an output MP4 file. Marks unavailable probe checks explicitly as NOT_CHECKED."""
    checks: list[CheckItem] = []
    probed: dict[str, Any] = {}
    probe_backend = "none"

    if not video_path.exists():
        checks.append(CheckItem("file_exists", "FAIL", f"File not found: {video_path}"))
        checks.append(CheckItem("file_non_empty", "NOT_CHECKED", "Skipped because file does not exist."))
        checks.append(CheckItem("mp4_probe", "NOT_CHECKED", "Skipped because file does not exist."))
        return _finalize_report(video_path, probe_backend, checks, probed)

    checks.append(CheckItem("file_exists", "PASS", f"Found file at {video_path}"))

    size_bytes = video_path.stat().st_size
    probed["file_size_bytes"] = size_bytes
    if size_bytes > 0:
        size_mb = size_bytes / (1024 * 1024)
        checks.append(CheckItem("file_non_empty", "PASS", f"Non-empty file ({size_bytes:,} bytes / {size_mb:.2f} MB)."))
    else:
        checks.append(CheckItem("file_non_empty", "FAIL", "File is 0 bytes (empty)."))
        return _finalize_report(video_path, probe_backend, checks, probed)

    has_pyav = importlib.util.find_spec("av") is not None and importlib.util.find_spec("numpy") is not None
    has_ffprobe = shutil.which("ffprobe") is not None

    if has_pyav:
        probe_backend = "PyAV (av)"
        try:
            probed.update(_probe_with_pyav(video_path))
            checks.append(CheckItem("mp4_readable", "PASS", "Opened and decoded all frames cleanly with PyAV."))
        except Exception as exc:
            checks.append(CheckItem("mp4_readable", "FAIL", f"Could not open/decode MP4 with PyAV: {exc}"))
            return _finalize_report(video_path, probe_backend, checks, probed)
    elif has_ffprobe:
        probe_backend = "ffprobe"
        try:
            probed.update(_probe_with_ffprobe(video_path))
            checks.append(CheckItem("mp4_readable", "PASS", "Probed stream metadata cleanly with ffprobe."))
        except Exception as exc:
            checks.append(CheckItem("mp4_readable", "FAIL", f"ffprobe failed to read MP4: {exc}"))
            return _finalize_report(video_path, probe_backend, checks, probed)
    else:
        reason = (
            "Neither PyAV (`av` + `numpy`) nor `ffprobe` is available in this environment. "
            "Activate the project `.venv` (or install an approved probe tool) to run MP4 stream checks."
        )
        checks.append(CheckItem("mp4_readable", "NOT_CHECKED", reason))
        checks.append(CheckItem("dimensions", "NOT_CHECKED", "Requires PyAV or ffprobe."))
        checks.append(CheckItem("fps", "NOT_CHECKED", "Requires PyAV or ffprobe."))
        checks.append(CheckItem("frame_count_and_duration", "NOT_CHECKED", "Requires PyAV or ffprobe."))
        checks.append(CheckItem("loop_seam_probe", "NOT_CHECKED", "Requires PyAV to decode first and last frames."))
        return _finalize_report(video_path, probe_backend, checks, probed)

    # Dimensions
    actual_w = probed.get("width")
    actual_h = probed.get("height")
    if expected:
        if actual_w == expected.width and actual_h == expected.height:
            checks.append(CheckItem("dimensions", "PASS", f"Matches expected {expected.width}x{expected.height}."))
        else:
            checks.append(
                CheckItem(
                    "dimensions",
                    "FAIL",
                    f"Expected {expected.width}x{expected.height}, found {actual_w}x{actual_h}.",
                )
            )
    else:
        checks.append(CheckItem("dimensions", "PASS", f"Detected {actual_w}x{actual_h} (no expected config supplied)."))

    # FPS
    actual_fps = probed.get("fps")
    if expected:
        if actual_fps is not None and abs(actual_fps - expected.fps) <= 0.05:
            checks.append(CheckItem("fps", "PASS", f"Matches expected {expected.fps} fps (probed: {actual_fps})."))
        else:
            checks.append(CheckItem("fps", "FAIL", f"Expected {expected.fps} fps, found {actual_fps}."))
    else:
        status = "PASS" if actual_fps else "WARN"
        checks.append(CheckItem("fps", status, f"Detected {actual_fps} fps (no expected config supplied)."))

    # Frame count and duration
    actual_frames = probed.get("frame_count")
    actual_duration = probed.get("duration_seconds")
    if expected:
        expected_frames = expected.frame_count
        expected_dur = expected.actual_duration
        frames_ok = actual_frames == expected_frames
        dur_ok = actual_duration is not None and abs(actual_duration - expected_dur) <= (1.5 / expected.fps)
        if frames_ok and dur_ok:
            checks.append(
                CheckItem(
                    "frame_count_and_duration",
                    "PASS",
                    f"Matches expected {expected_frames} frames ({actual_duration:.2f}s).",
                )
            )
        else:
            checks.append(
                CheckItem(
                    "frame_count_and_duration",
                    "FAIL",
                    f"Expected {expected_frames} frames (~{expected_dur:.2f}s), "
                    f"found {actual_frames} frames ({actual_duration}s).",
                )
            )
    else:
        checks.append(
            CheckItem(
                "frame_count_and_duration",
                "PASS",
                f"Detected {actual_frames} frames ({actual_duration}s).",
            )
        )

    # Codec & pixel format compatibility
    codec = probed.get("codec")
    pix_fmt = probed.get("pixel_format")
    if codec == "h264" and pix_fmt == "yuv420p":
        checks.append(CheckItem("codec_and_pix_fmt", "PASS", "Standard H.264 / yuv420p stream."))
    else:
        checks.append(
            CheckItem(
                "codec_and_pix_fmt",
                "WARN",
                f"Detected codec={codec}, pixel_format={pix_fmt}. Check target marketplace compatibility.",
            )
        )

    # Decoded loop seam probe
    seam_diff = probed.get("decoded_seam_mean_abs_diff")
    if seam_diff is None:
        checks.append(
            CheckItem(
                "loop_seam_probe",
                "NOT_CHECKED",
                "Pixel-level seam check requires PyAV frame decoding (not available with ffprobe alone).",
            )
        )
    elif seam_diff <= 4.0:
        checks.append(
            CheckItem(
                "loop_seam_probe",
                "PASS",
                f"Decoded last→first frame mean RGB diff is {seam_diff:.2f}/255 (smooth; still inspect visually on repeat).",
            )
        )
    else:
        checks.append(
            CheckItem(
                "loop_seam_probe",
                "WARN",
                f"Decoded last→first frame mean RGB diff is {seam_diff:.2f}/255. Inspect loop seam visually.",
            )
        )

    return _finalize_report(video_path, probe_backend, checks, probed)


def _finalize_report(
    video_path: Path,
    probe_backend: str,
    checks: list[CheckItem],
    probed: dict[str, Any],
) -> ValidationReport:
    statuses = {c.status for c in checks}
    if "FAIL" in statuses:
        overall = "FAIL"
    elif "NOT_CHECKED" in statuses:
        overall = "INCOMPLETE"
    elif "WARN" in statuses:
        overall = "PASS_WITH_WARNINGS"
    else:
        overall = "PASS"

    return ValidationReport(
        video_path=video_path,
        probe_backend=probe_backend,
        overall_status=overall,
        generated_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        checks=checks,
        probed_properties=probed,
        manual_review_checklist=MANUAL_REVIEW_CHECKLIST,
        disclaimer=(
            "Automated validation only verifies local technical file properties. "
            "It is not legal advice, not a marketplace acceptance guarantee, and does not upload files."
        ),
    )


def format_validation_report(report: ValidationReport) -> str:
    lines = [
        f"Validation Report for: {report.video_path}",
        f"Probe backend : {report.probe_backend}",
        f"Overall status: {report.overall_status}",
        "-" * 60,
    ]
    for check in report.checks:
        lines.append(f"[{check.status:11s}] {check.name}: {check.detail}")
    lines.append("-" * 60)
    lines.append("Manual review still required:")
    for item in report.manual_review_checklist:
        lines.append(f"  - {item}")
    lines.append("")
    lines.append(f"Note: {report.disclaimer}")
    return "\n".join(lines)


def write_validation_report(report: ValidationReport, output_dir: Path) -> Path:
    meta_dir = output_dir / "metadata"
    stem = f"{report.video_path.stem}_validation"
    report_path, _ = resolve_unique_path(meta_dir, stem, ".json")
    report_path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report_path
