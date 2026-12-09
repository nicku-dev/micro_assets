"""Factual metadata draft generation (JSON + Markdown summary)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any

from .config import EngineConfig, RenderProfile, resolve_unique_path
from .render import RenderResult

PALETTE_DESCRIPTORS: dict[str, tuple[str, list[str]]] = {
    "aurora": ("deep blue, teal, and cyan", ["blue", "teal", "cyan", "cool tones"]),
    "sunset": ("deep violet, magenta, coral, and warm amber", ["violet", "coral", "amber", "warm tones"]),
    "ocean": ("navy blue, ocean blue, and aqua", ["navy", "ocean blue", "aqua", "cool tones"]),
    "ember": ("dark crimson, burgundy, burnt orange, and gold", ["crimson", "orange", "gold", "warm tones"]),
    "pastel": ("slate indigo, muted lavender, soft rose, and cream", ["pastel", "lavender", "soft colors", "minimal"]),
    "custom": ("custom multi-tone color", ["multicolor", "gradient", "custom palette"]),
}

MANUAL_REVIEW_CHECKLIST = [
    "Loop seam: play the video on repeat and verify the transition from end to start looks smooth without a jump or pause.",
    "Banding and artifacts: inspect dark and mid-tone gradients at 100% zoom for color banding, macroblocking, or ringing.",
    "Compression quality: confirm motion stays clean without heavy compression smear.",
    "Flicker check: watch full duration to confirm there is no unintended flashing, strobing, or jitter.",
    "Originality and IP: confirm no third-party assets, logos, accidental text, or trademark-like shapes appear.",
    "Metadata accuracy: edit the draft title, description, and keywords so every word truthfully reflects the final clip.",
    "Marketplace rules: manually verify current technical specs (resolution, FPS, codec, duration, AI/procedural disclosure policies) on each marketplace before uploading.",
]


@dataclass(frozen=True)
class MetadataDraftResult:
    json_path: Path
    markdown_path: Path
    collision_avoided: bool
    payload: dict[str, Any]


def _aspect_ratio_label(width: int, height: int) -> str:
    g = math.gcd(width, height)
    return f"{width // g}:{height // g}"


def _resolution_label(width: int, height: int) -> str:
    if width == 3840 and height == 2160:
        return "4K UHD (3840x2160)"
    if width == 1920 and height == 1080:
        return "Full HD (1920x1080)"
    if width == 1280 and height == 720:
        return "HD (1280x720)"
    return f"{width}x{height}"


def build_metadata_payload(
    config: EngineConfig,
    render_result: RenderResult | None = None,
    profile_override: RenderProfile | None = None,
) -> dict[str, Any]:
    """Create a strictly factual metadata draft tied to actual configuration/render output."""
    profile = profile_override or config.final
    width = render_result.width if render_result else profile.width
    height = render_result.height if render_result else profile.height
    fps = render_result.fps if render_result else profile.fps
    frame_count = render_result.frame_count if render_result else profile.frame_count
    duration = render_result.duration_seconds if render_result else profile.actual_duration

    palette_desc, palette_keywords = PALETTE_DESCRIPTORS.get(
        config.visual.palette,
        PALETTE_DESCRIPTORS["custom"],
    )
    res_label = _resolution_label(width, height)
    aspect = _aspect_ratio_label(width, height)

    default_title = f"Abstract Smooth Flowing Gradient Motion Background Seamless Loop ({config.visual.palette.title()} Palette)"
    title = config.metadata.title or default_title

    default_description = (
        f"Original procedurally generated abstract gradient motion background featuring "
        f"smooth, slow-moving {palette_desc} color waves. Designed with periodic animation "
        f"timing for a continuous seamless loop ({duration:.2f} seconds at {fps} fps, {res_label}, {aspect}). "
        f"Suitable as a clean backdrop for presentations, titles, motion graphics, and digital media."
    )
    description = config.metadata.description or default_description

    base_keywords = [
        "abstract",
        "background",
        "gradient",
        "motion background",
        "seamless loop",
        "looping",
        "smooth",
        "flowing",
        "waves",
        "color gradient",
        "backdrop",
        "digital art",
        "minimal",
        "calm",
        "ambient",
        "modern",
        "presentation background",
        "video backdrop",
        "procedural",
        "soft light",
    ]
    keywords: list[str] = []
    seen: set[str] = set()
    for kw in base_keywords + palette_keywords + list(config.metadata.extra_keywords):
        clean = kw.strip().lower()
        if clean and clean not in seen:
            seen.add(clean)
            keywords.append(clean)

    file_size_bytes: int | None = None
    video_file_str: str | None = None
    if render_result and render_result.output_path.exists():
        file_size_bytes = render_result.output_path.stat().st_size
        video_file_str = str(render_result.output_path)

    return {
        "schema_version": "1.0",
        "status": "draft_requires_human_review",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": title,
        "description": description,
        "keywords": keywords,
        "technical_properties": {
            "project_name": config.name,
            "video_file": video_file_str,
            "file_size_bytes": file_size_bytes,
            "width": width,
            "height": height,
            "resolution_label": res_label,
            "aspect_ratio": aspect,
            "fps": fps,
            "duration_seconds": round(duration, 4),
            "frame_count": frame_count,
            "codec": render_result.encoder if render_result else "libx264 (configured)",
            "pixel_format": render_result.pixel_format if render_result else "yuv420p (configured)",
            "crf": profile.crf,
            "preset": profile.preset,
            "seed": config.seed,
            "palette": config.visual.palette,
            "colors_hex": config.visual.resolved_hex_colors(),
            "complexity": config.visual.complexity,
            "dither_strength": config.visual.dither_strength,
            "audio": "none",
        },
        "loop_method": {
            "technique": "Periodic trigonometric phase wrapping over theta = 2*pi*k/N (k = 0..N-1) using integer harmonic frequencies.",
            "limitation": "Lossy H.264 compression may introduce minor pixel-level differences between the final and initial frames; visually inspect playback on repeat.",
            "pre_encode_seam_mean_abs_diff": round(render_result.seam_mean_abs_diff, 4) if render_result else None,
            "pre_encode_step_mean_abs_diff": round(render_result.step_mean_abs_diff, 4) if render_result else None,
        },
        "disclaimer": (
            "This metadata is a local draft generated from technical settings. It is not legal advice "
            "and does not guarantee commercial eligibility or acceptance by any stock marketplace. "
            "Review all fields and marketplace rules manually before any upload."
        ),
        "manual_review_checklist": MANUAL_REVIEW_CHECKLIST,
    }


def _render_markdown_summary(payload: dict[str, Any]) -> str:
    tech = payload["technical_properties"]
    loop = payload["loop_method"]
    lines = [
        f"# Metadata Draft — {tech['project_name']}",
        "",
        f"> **Status:** Draft (manual human review required before any marketplace upload)  ",
        f"> **Generated (UTC):** {payload['generated_at_utc']}",
        "",
        "## Title",
        payload["title"],
        "",
        "## Description",
        payload["description"],
        "",
        f"## Keywords ({len(payload['keywords'])})",
        ", ".join(payload["keywords"]),
        "",
        "## Technical Properties",
        "| Property | Value |",
        "|---|---|",
        f"| Resolution | {tech['resolution_label']} ({tech['aspect_ratio']}) |",
        f"| FPS | {tech['fps']} |",
        f"| Duration | {tech['duration_seconds']} s ({tech['frame_count']} frames) |",
        f"| Codec / Pixel Format | {tech['codec']} / {tech['pixel_format']} |",
        f"| Seed / Palette | `{tech['seed']}` / `{tech['palette']}` ({', '.join(tech['colors_hex'])}) |",
        f"| Audio | {tech['audio']} |",
        f"| Output File | `{tech['video_file'] or 'not rendered yet'}` |",
        "",
        "## Loop Method & Limitation",
        f"- **Technique:** {loop['technique']}",
        f"- **Limitation:** {loop['limitation']}",
    ]
    if loop["pre_encode_seam_mean_abs_diff"] is not None:
        lines.append(
            f"- **Pre-encode continuity (0-255 RGB mean abs diff):** "
            f"seam (last→first) = `{loop['pre_encode_seam_mean_abs_diff']}`, "
            f"normal step (frame 0→1) = `{loop['pre_encode_step_mean_abs_diff']}`"
        )
    lines.extend(
        [
            "",
            "## Manual Review Checklist",
            *[f"- [ ] {item}" for item in payload["manual_review_checklist"]],
            "",
            "## Notice",
            payload["disclaimer"],
            "",
        ]
    )
    return "\n".join(lines)


def write_metadata_draft(
    config: EngineConfig,
    render_result: RenderResult | None = None,
    stem_override: str | None = None,
) -> MetadataDraftResult:
    """Write metadata draft as both JSON and Markdown without overwriting existing files."""
    payload = build_metadata_payload(config, render_result=render_result)
    meta_dir = config.output_dir / "metadata"

    if stem_override:
        base_stem = f"{stem_override}_metadata"
    elif render_result:
        base_stem = f"{render_result.output_path.stem}_metadata"
    else:
        base_stem = (
            f"{config.name}_final_{config.final.width}x{config.final.height}_"
            f"{config.final.fps}fps_seed{config.seed}_metadata"
        )

    json_path, json_collided = resolve_unique_path(meta_dir, base_stem, ".json")
    # Keep matching stem for .md if possible, still never overwriting
    md_path, md_collided = resolve_unique_path(meta_dir, json_path.stem, ".md")

    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown_summary(payload), encoding="utf-8")

    return MetadataDraftResult(
        json_path=json_path,
        markdown_path=md_path,
        collision_avoided=json_collided or md_collided,
        payload=payload,
    )
