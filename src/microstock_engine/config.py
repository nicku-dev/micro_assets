"""Configuration loading, validation, and safe non-overwriting file path helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
import tomllib
from typing import Any

VALID_PRESETS = {
    "ultrafast",
    "superfast",
    "veryfast",
    "faster",
    "fast",
    "medium",
    "slow",
    "slower",
    "veryslow",
}

PALETTES: dict[str, list[str]] = {
    "aurora": ["#09152B", "#144272", "#2C74B3", "#4FD1C5"],
    "sunset": ["#1F102E", "#6B215C", "#D95D39", "#F6AE2D"],
    "ocean": ["#031926", "#0B4F6C", "#1E81B0", "#76C7C0"],
    "ember": ["#180A0A", "#5C162E", "#B83B28", "#F29F05"],
    "pastel": ["#2B2D42", "#6C759F", "#C9ADA7", "#F2E9E4"],
}

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class ConfigError(ValueError):
    """Raised when configuration values are invalid or missing."""


@dataclass(frozen=True)
class RenderProfile:
    width: int
    height: int
    fps: int
    duration: float
    crf: int
    preset: str

    @property
    def frame_count(self) -> int:
        return round(self.duration * self.fps)

    @property
    def actual_duration(self) -> float:
        return self.frame_count / self.fps


@dataclass(frozen=True)
class VisualConfig:
    palette: str = "aurora"
    complexity: int = 2
    dither_strength: float = 0.75
    custom_colors: tuple[str, ...] = ("#0B132B", "#1C2541", "#3A506B", "#5BC0BE")

    def resolved_hex_colors(self) -> list[str]:
        if self.palette == "custom":
            return list(self.custom_colors)
        return list(PALETTES[self.palette])


@dataclass(frozen=True)
class MetadataConfig:
    title: str = ""
    description: str = ""
    extra_keywords: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class EngineConfig:
    name: str
    seed: int
    output_dir: Path
    final: RenderProfile
    preview: RenderProfile
    visual: VisualConfig
    metadata: MetadataConfig
    source_path: Path | None = None


def default_config_path(base_dir: Path | None = None) -> Path:
    root = base_dir or Path.cwd()
    preferred = root / "config.toml"
    if preferred.exists():
        return preferred
    return root / "config.example.toml"


def _validate_profile(profile: RenderProfile, label: str) -> None:
    if not isinstance(profile.width, int) or isinstance(profile.width, bool):
        raise ConfigError(f"[{label}] width must be a whole number (got {profile.width!r}).")
    if not isinstance(profile.height, int) or isinstance(profile.height, bool):
        raise ConfigError(f"[{label}] height must be a whole number (got {profile.height!r}).")
    if profile.width < 64 or profile.width > 7680:
        raise ConfigError(f"[{label}] width must be between 64 and 7680 pixels (got {profile.width}).")
    if profile.height < 64 or profile.height > 4320:
        raise ConfigError(f"[{label}] height must be between 64 and 4320 pixels (got {profile.height}).")
    if profile.width % 2 != 0 or profile.height % 2 != 0:
        raise ConfigError(
            f"[{label}] width ({profile.width}) and height ({profile.height}) must be even numbers "
            "for standard H.264 (yuv420p) MP4 encoding."
        )

    if not isinstance(profile.fps, int) or isinstance(profile.fps, bool):
        raise ConfigError(f"[{label}] fps must be a whole number (got {profile.fps!r}).")
    if profile.fps < 1 or profile.fps > 120:
        raise ConfigError(f"[{label}] fps must be between 1 and 120 (got {profile.fps}).")

    if not isinstance(profile.duration, (int, float)) or isinstance(profile.duration, bool):
        raise ConfigError(f"[{label}] duration must be a number in seconds (got {profile.duration!r}).")
    if profile.duration < 0.5 or profile.duration > 300.0:
        raise ConfigError(
            f"[{label}] duration must be between 0.5 and 300.0 seconds (got {profile.duration})."
        )
    if profile.frame_count < 2:
        raise ConfigError(
            f"[{label}] duration * fps must produce at least 2 frames for a motion loop."
        )

    if not isinstance(profile.crf, int) or isinstance(profile.crf, bool) or not (0 <= profile.crf <= 51):
        raise ConfigError(f"[{label}] crf must be an integer between 0 and 51 (got {profile.crf!r}).")
    if profile.preset not in VALID_PRESETS:
        allowed = ", ".join(sorted(VALID_PRESETS))
        raise ConfigError(f"[{label}] preset {profile.preset!r} is not supported. Choose from: {allowed}.")


def validate_config(cfg: EngineConfig) -> None:
    if not SAFE_NAME_RE.match(cfg.name):
        raise ConfigError(
            f"[project] name {cfg.name!r} must start with a letter or digit and use only "
            "letters, numbers, underscores, or hyphens (max 64 chars)."
        )
    if not isinstance(cfg.seed, int) or isinstance(cfg.seed, bool):
        raise ConfigError(f"[project] seed must be an integer (got {cfg.seed!r}).")

    _validate_profile(cfg.final, "final")
    _validate_profile(cfg.preview, "preview")

    valid_palettes = sorted(list(PALETTES.keys()) + ["custom"])
    if cfg.visual.palette not in valid_palettes:
        raise ConfigError(
            f"[visual] palette {cfg.visual.palette!r} is unknown. Choose from: {', '.join(valid_palettes)}."
        )
    if cfg.visual.palette == "custom":
        if not (3 <= len(cfg.visual.custom_colors) <= 5):
            raise ConfigError("[visual] custom_colors must contain between 3 and 5 hex colors.")
        for color in cfg.visual.custom_colors:
            if not isinstance(color, str) or not HEX_COLOR_RE.match(color):
                raise ConfigError(
                    f"[visual] invalid hex color {color!r} in custom_colors. Expected format like '#1C2541'."
                )

    if not isinstance(cfg.visual.complexity, int) or not (1 <= cfg.visual.complexity <= 3):
        raise ConfigError(
            f"[visual] complexity must be 1, 2, or 3 (got {cfg.visual.complexity!r})."
        )
    if not isinstance(cfg.visual.dither_strength, (int, float)) or not (0.0 <= cfg.visual.dither_strength <= 2.5):
        raise ConfigError(
            f"[visual] dither_strength must be between 0.0 and 2.5 (got {cfg.visual.dither_strength!r})."
        )


def load_config(
    config_path: Path | None = None,
    overrides: dict[str, Any] | None = None,
) -> EngineConfig:
    """Load TOML config (with sensible defaults) and apply optional CLI overrides."""
    path = config_path or default_config_path()
    raw: dict[str, Any] = {}
    resolved_source: Path | None = None

    if path.exists():
        try:
            with path.open("rb") as fh:
                raw = tomllib.load(fh)
            resolved_source = path.resolve()
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"Could not parse config file {path}: {exc}") from exc
    elif config_path is not None:
        raise ConfigError(f"Config file not found: {config_path}")

    project_raw = raw.get("project", {})
    final_raw = raw.get("final", {})
    preview_raw = raw.get("preview", {})
    visual_raw = raw.get("visual", {})
    meta_raw = raw.get("metadata", {})

    ov = overrides or {}

    name = str(ov.get("name") or project_raw.get("name", "abstract_gradient_loop"))
    seed = int(ov["seed"]) if ov.get("seed") is not None else int(project_raw.get("seed", 42))
    output_dir = Path(ov.get("output_dir") or project_raw.get("output_dir", "output"))

    final_profile = RenderProfile(
        width=int(ov["width"]) if ov.get("width") is not None else int(final_raw.get("width", 1920)),
        height=int(ov["height"]) if ov.get("height") is not None else int(final_raw.get("height", 1080)),
        fps=int(ov["fps"]) if ov.get("fps") is not None else int(final_raw.get("fps", 30)),
        duration=float(ov["duration"]) if ov.get("duration") is not None else float(final_raw.get("duration", 10.0)),
        crf=int(ov["crf"]) if ov.get("crf") is not None else int(final_raw.get("crf", 18)),
        preset=str(ov.get("preset") or final_raw.get("preset", "medium")),
    )

    preview_duration_default = float(preview_raw.get("duration", final_profile.duration))
    preview_profile = RenderProfile(
        width=int(ov["preview_width"]) if ov.get("preview_width") is not None else int(preview_raw.get("width", 640)),
        height=int(ov["preview_height"]) if ov.get("preview_height") is not None else int(preview_raw.get("height", 360)),
        fps=int(ov["preview_fps"]) if ov.get("preview_fps") is not None else int(preview_raw.get("fps", 15)),
        duration=float(ov["duration"]) if ov.get("duration") is not None else preview_duration_default,
        crf=int(preview_raw.get("crf", 24)),
        preset=str(preview_raw.get("preset", "veryfast")),
    )

    custom_colors = tuple(
        visual_raw.get("custom_colors", ["#0B132B", "#1C2541", "#3A506B", "#5BC0BE"])
    )
    visual = VisualConfig(
        palette=str(ov.get("palette") or visual_raw.get("palette", "aurora")),
        complexity=int(ov["complexity"]) if ov.get("complexity") is not None else int(visual_raw.get("complexity", 2)),
        dither_strength=float(visual_raw.get("dither_strength", 0.75)),
        custom_colors=custom_colors,
    )

    extra_kw = tuple(str(k).strip() for k in meta_raw.get("extra_keywords", []) if str(k).strip())
    metadata = MetadataConfig(
        title=str(meta_raw.get("title", "")).strip(),
        description=str(meta_raw.get("description", "")).strip(),
        extra_keywords=extra_kw,
    )

    cfg = EngineConfig(
        name=name,
        seed=seed,
        output_dir=output_dir,
        final=final_profile,
        preview=preview_profile,
        visual=visual,
        metadata=metadata,
        source_path=resolved_source,
    )
    validate_config(cfg)
    return cfg


def resolve_unique_path(directory: Path, stem: str, suffix: str) -> tuple[Path, bool]:
    """Return a non-colliding file path; never silently overwrites existing files.

    Returns (chosen_path, collision_avoided).
    """
    directory.mkdir(parents=True, exist_ok=True)
    clean_suffix = suffix if suffix.startswith(".") else f".{suffix}"
    candidate = directory / f"{stem}{clean_suffix}"
    if not candidate.exists():
        return candidate, False

    index = 2
    while True:
        numbered = directory / f"{stem}_{index:03d}{clean_suffix}"
        if not numbered.exists():
            return numbered, True
        index += 1
