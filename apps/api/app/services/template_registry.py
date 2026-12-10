"""Centralized Motion Template Registry, dynamic schema validation, and preset storage."""

from datetime import datetime, timezone
import re
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ActivityLog, AppSetting, Template
from shared.enums import RenderEngine

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

# Only Remotion compositions registered in the trusted project codebase may execute.
TRUSTED_REMOTION_COMPOSITIONS: dict[str, str] = {
    "AbstractGradient": "engines/remotion/src/compositions/AbstractGradient.tsx",
    "NeonWireframeWave": "engines/remotion/src/compositions/NeonWireframeWave.tsx",
    "PlexusSilhouette": "engines/remotion/src/compositions/PlexusSilhouette.tsx",
}

SUPPORTED_RESOLUTIONS: list[dict[str, Any]] = [
    {"label": "Full HD 1080p (16:9)", "width": 1920, "height": 1080},
    {"label": "4K UHD (16:9)", "width": 3840, "height": 2160},
    {"label": "Vertical HD (9:16)", "width": 1080, "height": 1920},
    {"label": "Square 1080 (1:1)", "width": 1080, "height": 1080},
    {"label": "HD 720p (16:9)", "width": 1280, "height": 720},
]

SUPPORTED_FPS: list[int] = [24, 25, 30, 60]


def get_builtin_template_definitions() -> list[dict[str, Any]]:
    """Return canonical built-in motion template registry definitions."""
    return [
        {
            "name": "Abstract Gradient Motion",
            "slug": "abstract-gradient-remotion",
            "category": "abstract",
            "engine": RenderEngine.REMOTION.value,
            "entry_path": "AbstractGradient",
            "description": (
                "Original seamless-loop multi-lobe abstract gradient motion template "
                "built with Remotion & React. Zero third-party assets."
            ),
            "default_params": {
                "colors": ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"],
                "speed": 1,
                "seed": 42,
                "softness": 68,
                "width": 1920,
                "height": 1080,
                "fps": 30,
                "duration_seconds": 10,
            },
            "parameter_schema": {
                "version": "1.1.0",
                "thumbnail_gradient": "linear-gradient(135deg, #0F172A 0%, #14B8A6 50%, #6366F1 100%)",
                "supported_resolutions": SUPPORTED_RESOLUTIONS,
                "supported_fps": SUPPORTED_FPS,
                "duration_constraints": {"min": 2, "max": 60, "default": 10},
                "fields": [
                    {
                        "key": "colors",
                        "label": "Color Palette",
                        "type": "color_palette",
                        "description": "Base background color followed by accent gradient lobes.",
                        "default": ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"],
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "softness",
                        "label": "Gradient Softness",
                        "type": "slider",
                        "description": "Radius percentage of each organic color lobe.",
                        "default": 68,
                        "min": 35,
                        "max": 90,
                        "step": 1,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "speed",
                        "label": "Loop Cycles",
                        "type": "slider",
                        "description": "Integer harmonic cycles per loop (preserves seamless boundary).",
                        "default": 1,
                        "min": 1,
                        "max": 5,
                        "step": 1,
                        "required": True,
                        "group": "Motion",
                        "advanced": False,
                    },
                    {
                        "key": "seed",
                        "label": "Random Seed",
                        "type": "seed",
                        "description": "Deterministic phase seed for reproducible renders.",
                        "default": 42,
                        "min": 0,
                        "max": 999999,
                        "step": 1,
                        "required": True,
                        "group": "Motion",
                        "advanced": True,
                    },
                    {
                        "key": "width",
                        "label": "Width (px)",
                        "type": "resolution",
                        "description": "Even pixel width for H.264/yuv420p encoding.",
                        "default": 1920,
                        "min": 320,
                        "max": 3840,
                        "step": 2,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "height",
                        "label": "Height (px)",
                        "type": "number",
                        "description": "Even pixel height for H.264/yuv420p encoding.",
                        "default": 1080,
                        "min": 240,
                        "max": 2160,
                        "step": 2,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "fps",
                        "label": "Frame Rate (FPS)",
                        "type": "fps",
                        "description": "Frames per second.",
                        "default": 30,
                        "options": [24, 25, 30, 60],
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "duration_seconds",
                        "label": "Duration (seconds)",
                        "type": "duration",
                        "description": "Total clip duration in seconds.",
                        "default": 10,
                        "min": 2,
                        "max": 60,
                        "step": 1,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                ],
            },
        },
        {
            "name": "Neon Wireframe Wave",
            "slug": "neon-wireframe-wave",
            "category": "motion_3d",
            "engine": RenderEngine.REMOTION.value,
            "entry_path": "NeonWireframeWave",
            "description": (
                "Flowing 3D perspective wireframe mesh over deep navy with neon magenta, "
                "violet, and subtle cyan highlights. Deterministic, seamless-looping, "
                "and designed with generous negative space for commercial stock video."
            ),
            "default_params": {
                "backgroundColor": "#050816",
                "primaryMeshColor": "#FF2E93",
                "secondaryMeshColor": "#8B5CF6",
                "accentColor": "#22D3EE",
                "glowIntensity": 0.55,
                "lineOpacity": 0.78,
                "lineThickness": 1.5,
                "waveAmplitude": 82,
                "waveFrequency": 2.2,
                "waveDensity": 26,
                "waveLayers": 3,
                "horizontalSpread": 1.35,
                "verticalPosition": 0.62,
                "animationSpeed": 1,
                "wavePhase": 0,
                "motionComplexity": 2,
                "loopMode": True,
                "seed": 108,
                "width": 1920,
                "height": 1080,
                "fps": 30,
                "duration_seconds": 10,
            },
            "parameter_schema": {
                "version": "1.0.0",
                "thumbnail_gradient": "linear-gradient(135deg, #050816 0%, #3B0764 45%, #FF2E93 78%, #22D3EE 100%)",
                "supported_resolutions": SUPPORTED_RESOLUTIONS,
                "supported_fps": SUPPORTED_FPS,
                "duration_constraints": {"min": 2, "max": 60, "default": 10},
                "fields": [
                    # Color & Appearance
                    {
                        "key": "backgroundColor",
                        "label": "Background Color",
                        "type": "color",
                        "description": "Deep canvas backdrop behind the wireframe mesh.",
                        "default": "#050816",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "primaryMeshColor",
                        "label": "Primary Mesh Color",
                        "type": "color",
                        "description": "Dominant neon wave ridge color (magenta/hot pink).",
                        "default": "#FF2E93",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "secondaryMeshColor",
                        "label": "Secondary Mesh Color",
                        "type": "color",
                        "description": "Mid-tone wave color (electric violet).",
                        "default": "#8B5CF6",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "accentColor",
                        "label": "Accent Color",
                        "type": "color",
                        "description": "Subtle futuristic edge highlight (cyan).",
                        "default": "#22D3EE",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "glowIntensity",
                        "label": "Glow Intensity",
                        "type": "slider",
                        "description": "Controlled neon bloom (keep moderate for crisp line clarity).",
                        "default": 0.55,
                        "min": 0.0,
                        "max": 1.2,
                        "step": 0.05,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "lineOpacity",
                        "label": "Line Opacity",
                        "type": "slider",
                        "description": "Base opacity of the foreground mesh layer.",
                        "default": 0.78,
                        "min": 0.15,
                        "max": 1.0,
                        "step": 0.02,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "lineThickness",
                        "label": "Line Thickness (px)",
                        "type": "slider",
                        "description": "Wireframe stroke width in pixels.",
                        "default": 1.5,
                        "min": 0.6,
                        "max": 4.0,
                        "step": 0.1,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    # Wave Geometry
                    {
                        "key": "waveAmplitude",
                        "label": "Wave Amplitude",
                        "type": "slider",
                        "description": "Vertical wave displacement height.",
                        "default": 82,
                        "min": 15,
                        "max": 180,
                        "step": 1,
                        "required": True,
                        "group": "Wave Geometry",
                        "advanced": False,
                    },
                    {
                        "key": "waveFrequency",
                        "label": "Wave Frequency",
                        "type": "slider",
                        "description": "Spatial frequency of organic wave undulations.",
                        "default": 2.2,
                        "min": 0.5,
                        "max": 5.0,
                        "step": 0.1,
                        "required": True,
                        "group": "Wave Geometry",
                        "advanced": False,
                    },
                    {
                        "key": "waveDensity",
                        "label": "Wave Density",
                        "type": "slider",
                        "description": "Mesh grid column count (higher = finer wireframe).",
                        "default": 26,
                        "min": 12,
                        "max": 48,
                        "step": 2,
                        "required": True,
                        "group": "Wave Geometry",
                        "advanced": False,
                    },
                    {
                        "key": "waveLayers",
                        "label": "Wave Layers",
                        "type": "slider",
                        "description": "Number of stacked 3D depth layers.",
                        "default": 3,
                        "min": 1,
                        "max": 5,
                        "step": 1,
                        "required": True,
                        "group": "Wave Geometry",
                        "advanced": False,
                    },
                    {
                        "key": "horizontalSpread",
                        "label": "Horizontal Spread",
                        "type": "slider",
                        "description": "Horizontal span multiplier across the viewport.",
                        "default": 1.35,
                        "min": 0.8,
                        "max": 1.9,
                        "step": 0.05,
                        "required": True,
                        "group": "Wave Geometry",
                        "advanced": True,
                    },
                    {
                        "key": "verticalPosition",
                        "label": "Vertical Position",
                        "type": "slider",
                        "description": "Normalized vertical anchor (0.62 leaves generous top copy space).",
                        "default": 0.62,
                        "min": 0.3,
                        "max": 0.82,
                        "step": 0.02,
                        "required": True,
                        "group": "Wave Geometry",
                        "advanced": True,
                    },
                    # Motion
                    {
                        "key": "animationSpeed",
                        "label": "Animation Speed",
                        "type": "slider",
                        "description": "Wave travel speed (rounded to integer cycles when Loop Mode is on).",
                        "default": 1,
                        "min": 1,
                        "max": 4,
                        "step": 1,
                        "required": True,
                        "group": "Motion",
                        "advanced": False,
                    },
                    {
                        "key": "wavePhase",
                        "label": "Wave Phase (rad)",
                        "type": "slider",
                        "description": "Initial phase offset in radians.",
                        "default": 0,
                        "min": 0,
                        "max": 6.28,
                        "step": 0.1,
                        "required": False,
                        "group": "Motion",
                        "advanced": True,
                    },
                    {
                        "key": "motionComplexity",
                        "label": "Motion Complexity",
                        "type": "select",
                        "description": "Number of harmonic wave octaves layered together.",
                        "default": 2,
                        "options": [
                            {"label": "1 — Minimal Smooth", "value": 1},
                            {"label": "2 — Balanced Organic", "value": 2},
                            {"label": "3 — Rich Multi-Harmonic", "value": 3},
                        ],
                        "required": True,
                        "group": "Motion",
                        "advanced": False,
                    },
                    {
                        "key": "loopMode",
                        "label": "Seamless Loop Mode",
                        "type": "toggle",
                        "description": "Enforces exact periodic 2*pi phase alignment at loop boundary.",
                        "default": True,
                        "required": True,
                        "group": "Motion",
                        "advanced": False,
                    },
                    {
                        "key": "seed",
                        "label": "Random Seed",
                        "type": "seed",
                        "description": "Deterministic seed controlling wave phase harmony.",
                        "default": 108,
                        "min": 0,
                        "max": 999999,
                        "step": 1,
                        "required": True,
                        "group": "Motion",
                        "advanced": True,
                    },
                    # Output
                    {
                        "key": "width",
                        "label": "Width (px)",
                        "type": "resolution",
                        "description": "Even pixel width (default 1920 Full HD).",
                        "default": 1920,
                        "min": 320,
                        "max": 3840,
                        "step": 2,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "height",
                        "label": "Height (px)",
                        "type": "number",
                        "description": "Even pixel height (default 1080 Full HD).",
                        "default": 1080,
                        "min": 240,
                        "max": 2160,
                        "step": 2,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "fps",
                        "label": "Frame Rate (FPS)",
                        "type": "fps",
                        "description": "Output frames per second (default 30).",
                        "default": 30,
                        "options": [24, 25, 30, 60],
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "duration_seconds",
                        "label": "Duration (seconds)",
                        "type": "duration",
                        "description": "Clip length in seconds (default 10).",
                        "default": 10,
                        "min": 2,
                        "max": 60,
                        "step": 1,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                ],
            },
        },
        {
            "name": "Plexus Holiday Silhouette",
            "slug": "plexus-silhouette",
            "category": "motion_3d",
            "engine": RenderEngine.REMOTION.value,
            "entry_path": "PlexusSilhouette",
            "description": (
                "Low-poly Delaunay wireframe & glowing node plexus constrained to original "
                "Christmas & New Year silhouettes (Leaping Reindeer, Stag Head, Christmas Tree, "
                "Snowflake, Champagne Toast) or custom SVG polygon, with drifting triangle shards "
                "and optional typography."
            ),
            "default_params": {
                "silhouette": "stag_head",
                "customPolygon": "",
                "scale": 0.78,
                "offsetX": 0,
                "offsetY": 0,
                "backgroundColor": "#040B1C",
                "lineColor": "#7DD3FC",
                "facetColor": "#38BDF8",
                "nodeColor": "#E0F2FE",
                "ambientGlowColor": "#0284C7",
                "facetOpacity": 0.16,
                "lineOpacity": 0.78,
                "lineThickness": 1.25,
                "nodeSize": 2.6,
                "glowIntensity": 0.65,
                "meshDensity": 60,
                "particleShards": 18,
                "displaceAmplitude": 4.5,
                "animationSpeed": 1,
                "loopMode": True,
                "seed": 2027,
                "overlayText": "",
                "textColor": "#38BDF8",
                "textSize": 180,
                "textPosition": "behind",
                "width": 1920,
                "height": 1080,
                "fps": 30,
                "duration_seconds": 10,
            },
            "parameter_schema": {
                "version": "1.0.0",
                "thumbnail_gradient": "linear-gradient(135deg, #040B1C 0%, #0C4A6E 55%, #38BDF8 100%)",
                "supported_resolutions": SUPPORTED_RESOLUTIONS,
                "supported_fps": SUPPORTED_FPS,
                "duration_constraints": {"min": 2, "max": 60, "default": 10},
                "fields": [
                    {
                        "key": "silhouette",
                        "label": "Silhouette Shape",
                        "type": "select",
                        "description": "Original seasonal/evergreen silhouette or custom polygon.",
                        "default": "stag_head",
                        "options": [
                            {"label": "Majestic Stag Head (Winter / New Year)", "value": "stag_head"},
                            {"label": "Leaping Reindeer (Christmas)", "value": "leaping_deer"},
                            {"label": "Christmas Pine Tree", "value": "christmas_tree"},
                            {"label": "Crystalline Snowflake (Winter)", "value": "snowflake"},
                            {"label": "Champagne Glasses Toast (New Year)", "value": "champagne_toast"},
                            {"label": "Custom Polygon Coordinates", "value": "custom_polygon"},
                        ],
                        "required": True,
                        "group": "Silhouette & Layout",
                        "advanced": False,
                    },
                    {
                        "key": "customPolygon",
                        "label": "Custom Polygon (0–100 coords)",
                        "type": "text",
                        "description": "Used when Silhouette is Custom Polygon, e.g. '50,10 85,85 15,85' (separate multiple shapes with ';').",
                        "default": "",
                        "required": False,
                        "group": "Silhouette & Layout",
                        "advanced": True,
                    },
                    {
                        "key": "scale",
                        "label": "Silhouette Scale",
                        "type": "slider",
                        "description": "Size of silhouette relative to canvas.",
                        "default": 0.78,
                        "min": 0.35,
                        "max": 1.25,
                        "step": 0.02,
                        "required": True,
                        "group": "Silhouette & Layout",
                        "advanced": False,
                    },
                    {
                        "key": "offsetX",
                        "label": "Horizontal Offset",
                        "type": "slider",
                        "description": "Shift silhouette left/right to leave copy space.",
                        "default": 0,
                        "min": -0.6,
                        "max": 0.6,
                        "step": 0.05,
                        "required": False,
                        "group": "Silhouette & Layout",
                        "advanced": True,
                    },
                    {
                        "key": "offsetY",
                        "label": "Vertical Offset",
                        "type": "slider",
                        "description": "Shift silhouette up/down.",
                        "default": 0,
                        "min": -0.5,
                        "max": 0.5,
                        "step": 0.05,
                        "required": False,
                        "group": "Silhouette & Layout",
                        "advanced": True,
                    },
                    # Color & Appearance
                    {
                        "key": "backgroundColor",
                        "label": "Background Color",
                        "type": "color",
                        "description": "Use #040B1C for Dark Neon or #FFFFFF for Clean Minimal Light.",
                        "default": "#040B1C",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "lineColor",
                        "label": "Wireframe Line Color",
                        "type": "color",
                        "description": "Color of triangulated plexus edges.",
                        "default": "#7DD3FC",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "facetColor",
                        "label": "Facet Fill Color",
                        "type": "color",
                        "description": "Translucent crystal facet tint inside triangles.",
                        "default": "#38BDF8",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "nodeColor",
                        "label": "Vertex Node Color",
                        "type": "color",
                        "description": "Glowing dots at triangle intersections.",
                        "default": "#E0F2FE",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "ambientGlowColor",
                        "label": "Ambient Halo Color",
                        "type": "color",
                        "description": "Soft atmospheric radial glow behind the silhouette.",
                        "default": "#0284C7",
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": True,
                    },
                    {
                        "key": "glowIntensity",
                        "label": "Glow Intensity",
                        "type": "slider",
                        "description": "Set 0 for crisp Clean Light mode, 0.5–0.8 for Dark Neon glow.",
                        "default": 0.65,
                        "min": 0.0,
                        "max": 1.2,
                        "step": 0.05,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "facetOpacity",
                        "label": "Facet Opacity",
                        "type": "slider",
                        "description": "Opacity of shimmering triangle faces.",
                        "default": 0.16,
                        "min": 0.0,
                        "max": 0.6,
                        "step": 0.02,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": False,
                    },
                    {
                        "key": "lineOpacity",
                        "label": "Line Opacity",
                        "type": "slider",
                        "description": "Wireframe line visibility.",
                        "default": 0.78,
                        "min": 0.15,
                        "max": 1.0,
                        "step": 0.02,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": True,
                    },
                    {
                        "key": "lineThickness",
                        "label": "Line Thickness (px)",
                        "type": "slider",
                        "description": "Stroke width of wireframe edges.",
                        "default": 1.25,
                        "min": 0.5,
                        "max": 3.5,
                        "step": 0.05,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": True,
                    },
                    {
                        "key": "nodeSize",
                        "label": "Node Radius (px)",
                        "type": "slider",
                        "description": "Size of glowing vertex dots.",
                        "default": 2.6,
                        "min": 0.8,
                        "max": 6.0,
                        "step": 0.2,
                        "required": True,
                        "group": "Color & Appearance",
                        "advanced": True,
                    },
                    # Plexus Geometry & Particles
                    {
                        "key": "meshDensity",
                        "label": "Mesh Density",
                        "type": "slider",
                        "description": "Controls Delaunay triangle density inside the silhouette.",
                        "default": 60,
                        "min": 20,
                        "max": 90,
                        "step": 5,
                        "required": True,
                        "group": "Plexus Geometry & Particles",
                        "advanced": False,
                    },
                    {
                        "key": "particleShards",
                        "label": "Floating Triangle Shards",
                        "type": "slider",
                        "description": "Number of disintegrating low-poly triangles drifting around the silhouette.",
                        "default": 18,
                        "min": 0,
                        "max": 40,
                        "step": 2,
                        "required": True,
                        "group": "Plexus Geometry & Particles",
                        "advanced": False,
                    },
                    {
                        "key": "displaceAmplitude",
                        "label": "Vertex Breathing Amplitude",
                        "type": "slider",
                        "description": "Organic motion amplitude of mesh vertices in pixels.",
                        "default": 4.5,
                        "min": 0.0,
                        "max": 16.0,
                        "step": 0.5,
                        "required": True,
                        "group": "Plexus Geometry & Particles",
                        "advanced": False,
                    },
                    # Motion
                    {
                        "key": "animationSpeed",
                        "label": "Animation Speed (Cycles)",
                        "type": "slider",
                        "description": "Harmonic cycles per seamless loop.",
                        "default": 1,
                        "min": 1,
                        "max": 4,
                        "step": 1,
                        "required": True,
                        "group": "Motion",
                        "advanced": False,
                    },
                    {
                        "key": "loopMode",
                        "label": "Seamless Loop Mode",
                        "type": "toggle",
                        "description": "Enforces exact periodic 2*pi phase boundary.",
                        "default": True,
                        "required": True,
                        "group": "Motion",
                        "advanced": False,
                    },
                    {
                        "key": "seed",
                        "label": "Random Seed",
                        "type": "seed",
                        "description": "Deterministic seed for vertex layout & shards.",
                        "default": 2027,
                        "min": 0,
                        "max": 999999,
                        "step": 1,
                        "required": True,
                        "group": "Motion",
                        "advanced": True,
                    },
                    # Optional Text Overlay
                    {
                        "key": "overlayText",
                        "label": "Optional Text (e.g. 2027)",
                        "type": "text",
                        "description": "Leave empty for clean copy-space stock video, or enter e.g. '2027'.",
                        "default": "",
                        "required": False,
                        "group": "Optional Text Overlay",
                        "advanced": False,
                    },
                    {
                        "key": "textColor",
                        "label": "Text Color",
                        "type": "color",
                        "description": "Color of optional text overlay.",
                        "default": "#38BDF8",
                        "required": False,
                        "group": "Optional Text Overlay",
                        "advanced": True,
                    },
                    {
                        "key": "textSize",
                        "label": "Text Size (px)",
                        "type": "slider",
                        "description": "Font size at 1080p reference resolution.",
                        "default": 180,
                        "min": 48,
                        "max": 320,
                        "step": 8,
                        "required": False,
                        "group": "Optional Text Overlay",
                        "advanced": True,
                    },
                    {
                        "key": "textPosition",
                        "label": "Text Position",
                        "type": "select",
                        "description": "Placement of optional text relative to the silhouette.",
                        "default": "behind",
                        "options": [
                            {"label": "Behind Silhouette (Atmospheric)", "value": "behind"},
                            {"label": "Bottom Center", "value": "bottom"},
                            {"label": "Right Side", "value": "right"},
                        ],
                        "required": False,
                        "group": "Optional Text Overlay",
                        "advanced": True,
                    },
                    # Output
                    {
                        "key": "width",
                        "label": "Width (px)",
                        "type": "resolution",
                        "description": "Even pixel width (default 1920 Full HD).",
                        "default": 1920,
                        "min": 320,
                        "max": 3840,
                        "step": 2,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "height",
                        "label": "Height (px)",
                        "type": "number",
                        "description": "Even pixel height (default 1080 Full HD).",
                        "default": 1080,
                        "min": 240,
                        "max": 2160,
                        "step": 2,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "fps",
                        "label": "Frame Rate (FPS)",
                        "type": "fps",
                        "description": "Output frames per second (default 30).",
                        "default": 30,
                        "options": [24, 25, 30, 60],
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                    {
                        "key": "duration_seconds",
                        "label": "Duration (seconds)",
                        "type": "duration",
                        "description": "Clip length in seconds (default 10).",
                        "default": 10,
                        "min": 2,
                        "max": 60,
                        "step": 1,
                        "required": True,
                        "group": "Output",
                        "advanced": False,
                    },
                ],
            },
        },
    ]


def ensure_builtin_templates(db: Session) -> None:
    """Seed built-in templates and upgrade legacy flat parameter_schema to rich fields schema."""
    changed = False
    for definition in get_builtin_template_definitions():
        existing = db.scalar(
            select(Template).where(Template.slug == definition["slug"])
        )
        if existing is None:
            tpl = Template(
                name=definition["name"],
                slug=definition["slug"],
                category=definition["category"],
                engine=definition["engine"],
                entry_path=definition["entry_path"],
                description=definition["description"],
                default_params=definition["default_params"],
                parameter_schema=definition["parameter_schema"],
                is_active=True,
            )
            db.add(tpl)
            db.flush()
            db.add(
                ActivityLog(
                    entity_type="template",
                    entity_id=tpl.id,
                    action="seeded",
                    summary=f"Registered built-in template '{tpl.name}' ({tpl.entry_path})",
                    actor="system",
                )
            )
            changed = True
        else:
            # Upgrade legacy flat schema (without 'fields') non-destructively
            schema = existing.parameter_schema or {}
            if "fields" not in schema:
                existing.parameter_schema = definition["parameter_schema"]
                if not existing.default_params:
                    existing.default_params = definition["default_params"]
                changed = True

    if changed:
        db.commit()


def validate_template_config(
    template: Template, config: dict[str, Any]
) -> dict[str, Any]:
    """Validate user-supplied config against the template's structured parameter_schema."""
    schema = dict(template.parameter_schema or {})
    fields = schema.get("fields", [])
    defaults = dict(template.default_params or {})
    normalized = {**defaults, **config}

    errors: list[str] = []
    warnings: list[str] = []

    for field in fields:
        key = field.get("key")
        if not key:
            continue
        ftype = field.get("type", "text")
        required = bool(field.get("required", False))
        val = normalized.get(key)

        if val is None or val == "":
            if required:
                errors.append(f"'{field.get('label', key)}' is required.")
            continue

        if ftype in {"number", "slider", "seed", "duration", "resolution", "fps"}:
            try:
                num = float(val)
            except (TypeError, ValueError):
                errors.append(f"'{field.get('label', key)}' must be a number.")
                continue
            min_v = field.get("min")
            max_v = field.get("max")
            if min_v is not None and num < float(min_v):
                errors.append(f"'{field.get('label', key)}' must be >= {min_v}.")
            if max_v is not None and num > float(max_v):
                errors.append(f"'{field.get('label', key)}' must be <= {max_v}.")
            if key in {"width", "height"} and int(num) % 2 != 0:
                errors.append(f"'{field.get('label', key)}' must be an even number for H.264.")

        elif ftype == "color":
            if not isinstance(val, str) or not HEX_COLOR_RE.match(val.strip()):
                errors.append(f"'{field.get('label', key)}' must be a valid #RRGGBB hex color.")

        elif ftype == "color_palette":
            if not isinstance(val, list) or len(val) < 2:
                errors.append(f"'{field.get('label', key)}' must include at least 2 hex colors.")
            else:
                for c in val:
                    if not isinstance(c, str) or not HEX_COLOR_RE.match(c.strip()):
                        errors.append(f"Invalid hex color '{c}' in '{field.get('label', key)}'.")
                        break

        elif ftype in {"toggle", "checkbox"}:
            if not isinstance(val, bool):
                errors.append(f"'{field.get('label', key)}' must be a boolean.")

    width = int(normalized.get("width", 1920))
    height = int(normalized.get("height", 1080))
    fps = int(normalized.get("fps", 30))
    duration = float(normalized.get("duration_seconds", 10.0))
    total_frames = max(1, int(round(duration * fps)))

    if width >= 3840:
        warnings.append("4K rendering requires higher disk space and longer render time.")
    if normalized.get("loopMode") is False:
        warnings.append("Loop Mode is disabled; clip will not align seamlessly at loop boundary.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "normalized_config": normalized,
        "estimated_output": {
            "width": width,
            "height": height,
            "fps": fps,
            "duration_seconds": duration,
            "total_frames": total_frames,
            "codec": "h264",
            "pixel_format": "yuv420p",
            "container": "mp4",
        },
    }


# ==================== PRESETS (stored in app_settings) ====================


def _preset_setting_key(template_id: str) -> str:
    return f"template_presets:{template_id}"


def list_template_presets(db: Session, template_id: str) -> list[dict[str, Any]]:
    setting = db.scalar(
        select(AppSetting).where(AppSetting.key == _preset_setting_key(template_id))
    )
    if setting is None or not isinstance(setting.value, dict):
        return []
    presets = setting.value.get("presets", [])
    return list(presets) if isinstance(presets, list) else []


def save_template_preset(
    db: Session,
    *,
    template: Template,
    name: str,
    description: str | None,
    config: dict[str, Any],
    actor: str = "creative_director",
) -> dict[str, Any]:
    key = _preset_setting_key(template.id)
    setting = db.scalar(select(AppSetting).where(AppSetting.key == key))
    presets = list_template_presets(db, template.id)

    now_iso = datetime.now(timezone.utc).isoformat()
    preset = {
        "id": str(uuid.uuid4()),
        "template_id": template.id,
        "name": name.strip(),
        "description": description.strip() if description and description.strip() else None,
        "config": config,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    presets.insert(0, preset)

    if setting is None:
        setting = AppSetting(
            key=key,
            value={"presets": presets},
            description=f"Saved configuration presets for template {template.slug}",
            is_secret=False,
        )
        db.add(setting)
    else:
        setting.value = {"presets": presets}

    db.add(
        ActivityLog(
            entity_type="template_preset",
            entity_id=preset["id"],
            action="created",
            summary=f"Saved preset '{preset['name']}' for template '{template.name}'",
            details={"template_id": template.id, "template_slug": template.slug},
            actor=actor,
        )
    )
    db.commit()
    return preset


def delete_template_preset(
    db: Session,
    *,
    template: Template,
    preset_id: str,
    actor: str = "creative_director",
) -> bool:
    key = _preset_setting_key(template.id)
    setting = db.scalar(select(AppSetting).where(AppSetting.key == key))
    if setting is None or not isinstance(setting.value, dict):
        return False

    presets = list(setting.value.get("presets", []))
    remaining = [p for p in presets if p.get("id") != preset_id]
    if len(remaining) == len(presets):
        return False

    setting.value = {"presets": remaining}
    db.add(
        ActivityLog(
            entity_type="template_preset",
            entity_id=preset_id,
            action="deleted",
            summary=f"Deleted preset {preset_id[:8]} from template '{template.name}'",
            actor=actor,
        )
    )
    db.commit()
    return True

