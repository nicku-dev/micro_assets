"""Safe cross-platform render runners for Remotion and Python procedural engines."""

from collections.abc import Callable
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REMOTION_DIR = PROJECT_ROOT / "engines" / "remotion"
DATA_DIR = PROJECT_ROOT / "data"

FRAME_PROGRESS_RE = re.compile(r"(\d+)\s*/\s*(\d+)")


class RenderCancelledError(Exception):
    """Raised when a job is cancelled mid-render."""


@dataclass
class RenderResult:
    output_path: Path
    log_path: Path
    engine: str


def _ensure_within_project(path: Path) -> Path:
    resolved = path.resolve()
    root_resolved = PROJECT_ROOT.resolve()
    if root_resolved not in resolved.parents and resolved != root_resolved:
        raise ValueError(f"Path escapes project directory: {resolved}")
    return resolved


def _resolve_npx() -> str:
    candidate = shutil.which("npx") or shutil.which("npx.cmd")
    if not candidate:
        raise RuntimeError("npx executable not found on PATH. Install Node.js/npm first.")
    return candidate


def render_with_remotion(
    *,
    composition_id: str,
    output_path: Path,
    log_path: Path,
    params: dict,
    on_progress: Callable[[float], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> RenderResult:
    """Execute Remotion CLI render safely with streaming progress and log persistence."""
    out_file = _ensure_within_project(output_path)
    log_file = _ensure_within_project(log_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    if not (REMOTION_DIR / "node_modules").exists():
        raise RuntimeError(
            "Remotion dependencies are not installed in engines/remotion/. "
            "Run 'cd engines/remotion && npm install'."
        )

    width = int(params.get("width", 1920))
    height = int(params.get("height", 1080))
    fps = int(params.get("fps", 30))
    duration_seconds = float(params.get("duration_seconds", 10.0))
    duration_in_frames = max(1, int(round(duration_seconds * fps)))

    # Forward all template-specific schema params dynamically so any Remotion
    # composition (AbstractGradient, NeonWireframeWave, future templates) works cleanly.
    props_payload = dict(params)
    props_payload["width"] = width
    props_payload["height"] = height
    props_payload["fps"] = fps
    props_payload["durationInFrames"] = duration_in_frames

    npx_bin = _resolve_npx()

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", encoding="utf-8", delete=False, dir=str(log_file.parent)
    ) as tmp_props:
        json.dump(props_payload, tmp_props)
        props_file = Path(tmp_props.name)

    cmd = [
        npx_bin,
        "remotion",
        "render",
        "src/index.ts",
        composition_id,
        str(out_file),
        f"--props={props_file}",
        "--codec=h264",
        "--pixel-format=yuv420p",
        "--log=info",
    ]

    try:
        with log_file.open("w", encoding="utf-8") as log_fh:
            log_fh.write(f"[remotion] Command: {' '.join(cmd)}\n")
            log_fh.write(f"[remotion] Props: {json.dumps(props_payload)}\n\n")
            log_fh.flush()

            process = subprocess.Popen(
                cmd,
                cwd=str(REMOTION_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            assert process.stdout is not None
            last_pct = 0.0
            for raw_line in process.stdout:
                log_fh.write(raw_line)
                log_fh.flush()

                if is_cancelled and is_cancelled():
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    log_fh.write("\n[remotion] Render cancelled by user.\n")
                    raise RenderCancelledError("Render job was cancelled.")

                if on_progress:
                    match = FRAME_PROGRESS_RE.search(raw_line)
                    if match:
                        cur, tot = int(match.group(1)), int(match.group(2))
                        if tot > 0 and cur <= tot:
                            pct = round(min(95.0, (cur / tot) * 90.0), 1)
                            if pct > last_pct:
                                last_pct = pct
                                on_progress(pct)
                    elif "stitch" in raw_line.lower():
                        if last_pct < 95.0:
                            last_pct = 95.0
                            on_progress(95.0)

            return_code = process.wait()
            if return_code != 0:
                raise RuntimeError(
                    f"Remotion render failed with exit code {return_code}. See log: {log_file.name}"
                )

            if not out_file.exists() or out_file.stat().st_size == 0:
                raise RuntimeError("Remotion finished but output video file is missing or empty.")

            if on_progress:
                on_progress(100.0)

            return RenderResult(output_path=out_file, log_path=log_file, engine="remotion")
    finally:
        props_file.unlink(missing_ok=True)


def render_with_python_procedural(
    *,
    output_path: Path,
    log_path: Path,
    params: dict,
    on_progress: Callable[[float], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> RenderResult:
    """Fallback render using the preserved procedural numpy+PyAV engine in src/microstock_engine."""
    out_file = _ensure_within_project(output_path)
    log_file = _ensure_within_project(log_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    src_dir = str(PROJECT_ROOT / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)

    from fractions import Fraction  # noqa: E402
    import av  # noqa: E402
    from microstock_engine.render import AbstractGradientScene  # noqa: E402

    width = int(params.get("width", 1920))
    height = int(params.get("height", 1080))
    fps = int(params.get("fps", 30))
    duration_seconds = float(params.get("duration_seconds", 10.0))
    seed = int(params.get("seed", 42))
    raw_colors = params.get("colors") or ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"]
    hex_colors = [c for c in raw_colors if isinstance(c, str) and len(c) == 7 and c.startswith("#")]
    if len(hex_colors) < 2:
        hex_colors = ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"]

    total_frames = max(1, int(round(duration_seconds * fps)))
    scene = AbstractGradientScene(
        width=width,
        height=height,
        seed=seed,
        hex_colors=hex_colors,
        complexity=2,
        dither_strength=0.6,
    )

    temp_path = out_file.with_name(f".tmp_{out_file.name}")

    with log_file.open("w", encoding="utf-8") as log_fh:
        log_fh.write(
            f"[python_procedural] Rendering {width}x{height} @ {fps}fps ({total_frames} frames) "
            f"(seed={seed}, colors={hex_colors}) -> {out_file}\n"
        )
        log_fh.flush()

        try:
            container = av.open(
                str(temp_path), mode="w", format="mp4", options={"movflags": "+faststart"}
            )
            try:
                stream = container.add_stream("libx264", rate=Fraction(fps, 1))
                stream.width = width
                stream.height = height
                stream.pix_fmt = "yuv420p"
                stream.options = {"crf": "18", "preset": "medium"}

                for frame_idx in range(total_frames):
                    if is_cancelled and is_cancelled():
                        log_fh.write("[python_procedural] Cancelled by user.\n")
                        raise RenderCancelledError("Render job was cancelled.")

                    rgb = scene.render_frame(frame_idx, total_frames)
                    frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
                    for packet in stream.encode(frame):
                        container.mux(packet)

                    if on_progress and (frame_idx % max(1, total_frames // 20) == 0):
                        on_progress(round(((frame_idx + 1) / total_frames) * 95.0, 1))

                for packet in stream.encode():
                    container.mux(packet)
            finally:
                container.close()

            temp_path.replace(out_file)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise

        log_fh.write(
            f"[python_procedural] Render succeeded. Size: {out_file.stat().st_size} bytes.\n"
        )

    if on_progress:
        on_progress(100.0)

    return RenderResult(output_path=out_file, log_path=log_file, engine="python_procedural")


def render_remotion_still_preview(
    *,
    composition_id: str,
    output_path: Path,
    params: dict,
    frame: int = 0,
) -> Path:
    """Render a fast JPEG still preview frame from Remotion using live template params."""
    out_file = _ensure_within_project(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    if not (REMOTION_DIR / "node_modules").exists():
        raise RuntimeError(
            "Remotion dependencies are not installed in engines/remotion/."
        )

    npx_bin = _resolve_npx()
    fps = int(params.get("fps", 30))
    duration_seconds = float(params.get("duration_seconds", 10.0))
    # Cap preview resolution to 854x480 (maintaining aspect ratio & even dims) for fast turnaround
    req_w = int(params.get("width", 1920))
    req_h = int(params.get("height", 1080))
    scale = min(1.0, 854.0 / max(1, req_w))
    prev_w = max(320, int(round((req_w * scale) / 2)) * 2)
    prev_h = max(240, int(round((req_h * scale) / 2)) * 2)

    props_payload = dict(params)
    props_payload["width"] = prev_w
    props_payload["height"] = prev_h
    props_payload["fps"] = fps
    props_payload["durationInFrames"] = max(1, int(round(duration_seconds * fps)))

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", encoding="utf-8", delete=False, dir=str(out_file.parent)
    ) as tmp_props:
        json.dump(props_payload, tmp_props)
        props_file = Path(tmp_props.name)

    cmd = [
        npx_bin,
        "remotion",
        "still",
        "src/index.ts",
        composition_id,
        str(out_file),
        f"--frame={max(0, int(frame))}",
        f"--props={props_file}",
        "--image-format=jpeg",
        "--jpeg-quality=85",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(REMOTION_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if proc.returncode != 0 or not out_file.exists() or out_file.stat().st_size == 0:
            raise RuntimeError(
                f"Remotion preview render failed (exit {proc.returncode}): {proc.stderr[-400:]}"
            )
        return out_file
    finally:
        props_file.unlink(missing_ok=True)
