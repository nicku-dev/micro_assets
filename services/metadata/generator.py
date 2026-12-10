"""Factual draft metadata generator for Adobe Stock and Pond5.

Generated metadata always starts in `draft` status and must be reviewed and
edited by the Creative Director before manual marketplace upload.
"""

from dataclasses import dataclass
from typing import Any


@dataclass
class DraftMetadataPayload:
    title: str
    description: str
    keywords: list[str]
    marketplace_metadata: dict[str, Any]
    technical_properties: dict[str, Any]


def build_metadata_draft(
    *,
    asset_title: str,
    niche: str | None = None,
    visual_style: str | None = None,
    motion_type: str | None = None,
    loop_required: bool = True,
    idea_keywords: list[str] | None = None,
    width: int | None = None,
    height: int | None = None,
    fps: float | None = None,
    duration_seconds: float | None = None,
    codec: str | None = None,
    file_size_bytes: int | None = None,
) -> DraftMetadataPayload:
    """Create a clean, factual draft metadata bundle for human review."""
    res_label = ""
    if width and height:
        if width >= 3840:
            res_label = "4K UHD"
        elif width >= 1920:
            res_label = "Full HD 1080p"
        else:
            res_label = f"{width}x{height}"

    loop_phrase = "Looping" if loop_required else "Motion"
    title_parts = [asset_title.strip()]
    if visual_style and visual_style.lower() not in asset_title.lower():
        title_parts.append(visual_style.strip())
    if loop_required and "loop" not in asset_title.lower():
        title_parts.append("Background Loop")
    draft_title = " — ".join(title_parts)[:180]

    desc_sentences = [
        f"Original procedural {loop_phrase.lower()} motion graphic: {asset_title.strip()}."
    ]
    if visual_style or motion_type:
        style_desc = ", ".join(filter(None, [visual_style, motion_type]))
        desc_sentences.append(f"Visual direction: {style_desc}.")
    if niche:
        desc_sentences.append(f"Designed for {niche} and commercial video editing projects.")
    tech_bits = []
    if res_label:
        tech_bits.append(f"{res_label} ({width}x{height})")
    if fps:
        tech_bits.append(f"{fps:g} fps")
    if duration_seconds:
        tech_bits.append(f"{duration_seconds:g}s")
    if tech_bits:
        desc_sentences.append(f"Technical specs: {', '.join(tech_bits)}.")
    if loop_required:
        desc_sentences.append(
            "Note: Intended for seamless looping; verify loop seam manually during review."
        )
    draft_description = " ".join(desc_sentences)

    base_keywords = [
        "abstract",
        "background",
        "motion graphics",
        "minimal",
        "modern",
        "smooth",
        "gradient",
    ]
    if loop_required:
        base_keywords.append("seamless loop")
    if res_label == "4K UHD":
        base_keywords.append("4k")
    elif res_label == "Full HD 1080p":
        base_keywords.append("hd")

    combined = [
        k.strip().lower()
        for k in list(idea_keywords or []) + base_keywords
        if k and k.strip()
    ]
    deduped_keywords = list(dict.fromkeys(combined))[:45]

    technical_properties = {
        "width": width,
        "height": height,
        "fps": fps,
        "duration_seconds": duration_seconds,
        "codec": codec,
        "file_size_bytes": file_size_bytes,
        "resolution_label": res_label or None,
    }

    marketplace_metadata = {
        "adobe_stock": {
            "suggested_category": "Graphic Resources / Backgrounds",
            "title_max_chars": 200,
            "recommended_keyword_count": "15-49",
            "draft_title": draft_title[:200],
            "draft_keywords": deduped_keywords[:45],
            "release_required": False,
            "notes": "Review manually against latest Adobe Stock generative/procedural disclosure rules.",
        },
        "pond5": {
            "suggested_category": "Abstract / Backgrounds",
            "title_max_chars": 255,
            "recommended_keyword_count": "10-50",
            "draft_title": draft_title[:255],
            "draft_keywords": deduped_keywords[:45],
            "editorial": False,
            "notes": "Review manually against Pond5 technical codec and pricing guidelines.",
        },
    }

    return DraftMetadataPayload(
        title=draft_title,
        description=draft_description,
        keywords=deduped_keywords,
        marketplace_metadata=marketplace_metadata,
        technical_properties=technical_properties,
    )

