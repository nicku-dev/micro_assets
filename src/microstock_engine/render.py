"""Original procedural seamless-loop abstract gradient video renderer."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import importlib.util
import math
from pathlib import Path
import time
from typing import Callable

from .config import EngineConfig, RenderProfile, resolve_unique_path


class DependencyError(RuntimeError):
    """Raised when a required rendering/encoding library is missing."""


@dataclass(frozen=True)
class RenderResult:
    mode: str
    output_path: Path
    collision_avoided: bool
    width: int
    height: int
    fps: int
    frame_count: int
    duration_seconds: float
    elapsed_seconds: float
    encoder: str
    pixel_format: str
    seed: int
    palette: str
    seam_mean_abs_diff: float
    step_mean_abs_diff: float


def check_render_backend() -> dict[str, bool]:
    return {
        "numpy": importlib.util.find_spec("numpy") is not None,
        "av": importlib.util.find_spec("av") is not None,
    }


def _hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
    )


class AbstractGradientScene:
    """Deterministic, periodic procedural abstract gradient field.

    Loop method:
    Every moving element (color lobe orbits and smooth domain warp phases) uses
    integer harmonic multiples of theta = 2 * pi * frame_index / total_frames
    for frame_index in [0, total_frames - 1]. Because sin/cos repeat cleanly
    every 2 * pi, the step from the final frame back to frame 0 matches the
    normal single-frame step with no duplicate frame and no abrupt cut.
    """

    def __init__(self, width: int, height: int, seed: int, hex_colors: list[str], complexity: int, dither_strength: float):
        import numpy as np

        self.np = np
        self.width = width
        self.height = height
        self.seed = seed
        self.complexity = complexity
        self.dither_strength = dither_strength

        rng = np.random.default_rng(seed)

        # Aspect-corrected coordinate grid in roughly [-1, 1]
        aspect = width / float(height)
        xs = np.linspace(-aspect, aspect, width, dtype=np.float32)
        ys = np.linspace(-1.0, 1.0, height, dtype=np.float32)
        self.gx, self.gy = np.meshgrid(xs, ys)

        # Palette RGB values in [0, 1]
        self.colors = np.array([_hex_to_rgb01(c) for c in hex_colors], dtype=np.float32)
        self.num_colors = len(self.colors)

        # Generate smooth, slow-moving color lobes (2 lobes per palette color for rich blending)
        self.num_lobes = self.num_colors * 2
        self.lobe_color_idx = np.arange(self.num_lobes) % self.num_colors

        # Spread centers evenly around the canvas with deterministic jitter
        base_angles = np.linspace(0.0, 2.0 * math.pi, self.num_lobes, endpoint=False)
        base_angles += rng.uniform(-0.35, 0.35, size=self.num_lobes)
        base_radii = rng.uniform(0.25, 0.72, size=self.num_lobes)

        self.cx0 = (np.cos(base_angles) * base_radii * aspect * 0.85).astype(np.float32)
        self.cy0 = (np.sin(base_angles) * base_radii * 0.85).astype(np.float32)

        # Gentle orbital motion parameters (integer harmonics only -> exact 2*pi loop)
        self.orbit_rx = rng.uniform(0.18, 0.42, size=self.num_lobes).astype(np.float32) * aspect * 0.75
        self.orbit_ry = rng.uniform(0.18, 0.42, size=self.num_lobes).astype(np.float32) * 0.75
        self.phase_x = rng.uniform(0.0, 2.0 * math.pi, size=self.num_lobes).astype(np.float32)
        self.phase_y = rng.uniform(0.0, 2.0 * math.pi, size=self.num_lobes).astype(np.float32)

        # Keep frequencies small (1 or 2 cycles per loop) to avoid rapid motion or flicker
        max_freq = 1 if complexity == 1 else 2
        self.freq_x = rng.integers(1, max_freq + 1, size=self.num_lobes)
        self.freq_y = rng.integers(1, max_freq + 1, size=self.num_lobes)

        # Soft Gaussian falloff widths (large values = silky smooth gradients, no harsh shapes)
        self.inv_spread = (1.0 / rng.uniform(0.55, 1.15, size=self.num_lobes)).astype(np.float32)
        self.lobe_weight = rng.uniform(0.85, 1.25, size=self.num_lobes).astype(np.float32)

        # Gentle periodic domain-warp parameters
        self.warp_amp = float(0.10 + 0.06 * complexity)
        self.warp_phase_a = float(rng.uniform(0.0, 2.0 * math.pi))
        self.warp_phase_b = float(rng.uniform(0.0, 2.0 * math.pi))
        self.warp_phase_c = float(rng.uniform(0.0, 2.0 * math.pi))
        self.warp_kx = float(rng.uniform(1.1, 1.7))
        self.warp_ky = float(rng.uniform(1.1, 1.7))

        # Fixed deterministic spatial triangular dither (breaks up 8-bit banding with zero shimmer)
        if dither_strength > 0.0:
            u1 = rng.random((height, width, 3), dtype=np.float32)
            u2 = rng.random((height, width, 3), dtype=np.float32)
            self.dither = (u1 - u2) * np.float32(dither_strength)
        else:
            self.dither = None

    def render_frame(self, frame_index: int, total_frames: int):
        """Render a single RGB uint8 frame (height, width, 3) at periodic phase theta."""
        np = self.np
        theta = (2.0 * math.pi * frame_index) / float(total_frames)

        # Smooth, low-frequency periodic coordinate warp
        wx = self.gx + self.warp_amp * np.sin(self.gy * self.warp_ky + math.cos(theta + self.warp_phase_a) * 1.4 + theta)
        wy = self.gy + self.warp_amp * np.cos(self.gx * self.warp_kx + math.sin(theta + self.warp_phase_b) * 1.4 - theta)

        if self.complexity >= 3:
            wx = wx + (self.warp_amp * 0.45) * np.sin((self.gx + self.gy) * 1.25 + 2.0 * theta + self.warp_phase_c)
            wy = wy + (self.warp_amp * 0.45) * np.cos((self.gx - self.gy) * 1.25 - 2.0 * theta + self.warp_phase_c)

        # Accumulate smooth weighted color field
        accum = np.zeros((self.height, self.width, 3), dtype=np.float32)
        weight_sum = np.full((self.height, self.width, 1), 1e-5, dtype=np.float32)

        for i in range(self.num_lobes):
            cx = float(self.cx0[i]) + float(self.orbit_rx[i]) * math.cos(self.freq_x[i] * theta + float(self.phase_x[i]))
            cy = float(self.cy0[i]) + float(self.orbit_ry[i]) * math.sin(self.freq_y[i] * theta + float(self.phase_y[i]))

            dx = wx - cx
            dy = wy - cy
            dist2 = dx * dx + dy * dy
            w = np.exp(-dist2 * self.inv_spread[i]) * self.lobe_weight[i]
            w3 = w[:, :, np.newaxis]
            accum += w3 * self.colors[self.lobe_color_idx[i]]
            weight_sum += w3

        rgb = accum / weight_sum

        # Subtle silky vignette/depth breathing (periodic, gentle, no flicker)
        radial = np.clip(self.gx * self.gx * 0.18 + self.gy * self.gy * 0.22, 0.0, 1.0)
        vignette = (1.0 - 0.14 * radial)[:, :, np.newaxis]
        rgb = np.clip(rgb * vignette, 0.0, 1.0)

        # Convert to 8-bit RGB with optional deterministic spatial dithering
        rgb_255 = rgb * 255.0
        if self.dither is not None:
            rgb_255 = rgb_255 + self.dither

        return np.clip(np.rint(rgb_255), 0, 255).astype(np.uint8)


def render_video(
    config: EngineConfig,
    mode: str,
    progress_callback: Callable[[int, int, float], None] | None = None,
) -> RenderResult:
    """Render either a 'preview' or 'final' MP4 video according to EngineConfig."""
    if mode not in {"preview", "final"}:
        raise ValueError(f"Unsupported render mode: {mode!r}. Expected 'preview' or 'final'.")

    backend = check_render_backend()
    missing = [name for name, available in backend.items() if not available]
    if missing:
        raise DependencyError(
            "Missing required Python packages for MP4 rendering: "
            + ", ".join(missing)
            + ". Install them in your project virtual environment (e.g., `pip install numpy av`) "
            "after reviewing README.md."
        )

    import av
    import numpy as np

    profile: RenderProfile = config.preview if mode == "preview" else config.final
    subdir = "previews" if mode == "preview" else "final"
    target_dir = config.output_dir / subdir
    stem = f"{config.name}_{mode}_{profile.width}x{profile.height}_{profile.fps}fps_seed{config.seed}"
    output_path, collision_avoided = resolve_unique_path(target_dir, stem, ".mp4")

    # Write to a project-owned temporary file first, then atomically rename on success
    temp_path = output_path.with_name(f".tmp_{output_path.name}")

    scene = AbstractGradientScene(
        width=profile.width,
        height=profile.height,
        seed=config.seed,
        hex_colors=config.visual.resolved_hex_colors(),
        complexity=config.visual.complexity,
        dither_strength=config.visual.dither_strength,
    )

    total_frames = profile.frame_count
    start_time = time.perf_counter()
    first_frame: np.ndarray | None = None
    second_frame: np.ndarray | None = None
    last_frame: np.ndarray | None = None

    try:
        container = av.open(str(temp_path), mode="w", format="mp4", options={"movflags": "+faststart"})
        try:
            stream = container.add_stream("libx264", rate=Fraction(profile.fps, 1))
            stream.width = profile.width
            stream.height = profile.height
            stream.pix_fmt = "yuv420p"
            stream.options = {
                "crf": str(profile.crf),
                "preset": profile.preset,
                "profile": "high",
            }
            # Explicit BT.709 color signaling for clean HD/4K playback
            stream.codec_context.color_primaries = 1  # bt709
            stream.codec_context.color_trc = 1        # bt709
            stream.codec_context.colorspace = 1       # bt709

            last_report_time = start_time
            for idx in range(total_frames):
                rgb = scene.render_frame(idx, total_frames)
                if idx == 0:
                    first_frame = rgb.copy()
                elif idx == 1:
                    second_frame = rgb.copy()
                if idx == total_frames - 1:
                    last_frame = rgb.copy()

                video_frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
                video_frame.pts = idx
                for packet in stream.encode(video_frame):
                    container.mux(packet)

                now = time.perf_counter()
                if progress_callback and (idx + 1 == total_frames or (now - last_report_time) >= 1.0):
                    progress_callback(idx + 1, total_frames, now - start_time)
                    last_report_time = now

            # Flush remaining packets
            for packet in stream.encode(None):
                container.mux(packet)
        finally:
            container.close()

        temp_path.replace(output_path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
        raise

    elapsed = time.perf_counter() - start_time

    seam_diff = 0.0
    step_diff = 0.0
    if first_frame is not None and last_frame is not None:
        seam_diff = float(np.mean(np.abs(first_frame.astype(np.float32) - last_frame.astype(np.float32))))
    if first_frame is not None and second_frame is not None:
        step_diff = float(np.mean(np.abs(second_frame.astype(np.float32) - first_frame.astype(np.float32))))

    return RenderResult(
        mode=mode,
        output_path=output_path,
        collision_avoided=collision_avoided,
        width=profile.width,
        height=profile.height,
        fps=profile.fps,
        frame_count=total_frames,
        duration_seconds=profile.actual_duration,
        elapsed_seconds=elapsed,
        encoder="libx264 (H.264 via PyAV)",
        pixel_format="yuv420p",
        seed=config.seed,
        palette=config.visual.palette,
        seam_mean_abs_diff=seam_diff,
        step_mean_abs_diff=step_diff,
    )
