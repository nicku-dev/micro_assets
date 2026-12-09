"""Beginner-friendly command-line interface for Microstock Engine."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
import shutil
import sys
from typing import Any

from . import __version__
from .config import ConfigError, EngineConfig, default_config_path, load_config
from .metadata import write_metadata_draft
from .render import DependencyError, render_video
from .validate import format_validation_report, validate_video, write_validation_report


def _add_common_override_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to TOML config file (defaults to config.toml if present, else config.example.toml).",
    )
    parser.add_argument("--name", type=str, default=None, help="Base output filename prefix.")
    parser.add_argument("--output-dir", type=Path, default=None, help="Root output directory (default: output).")
    parser.add_argument("--width", type=int, default=None, help="Override final video width (even integer).")
    parser.add_argument("--height", type=int, default=None, help="Override final video height (even integer).")
    parser.add_argument("--fps", type=int, default=None, help="Override final video FPS.")
    parser.add_argument("--duration", type=float, default=None, help="Override duration in seconds.")
    parser.add_argument("--seed", type=int, default=None, help="Override deterministic random seed.")
    parser.add_argument(
        "--palette",
        type=str,
        default=None,
        help="Override color palette preset (aurora, sunset, ocean, ember, pastel, custom).",
    )
    parser.add_argument("--complexity", type=int, default=None, help="Override motion complexity (1, 2, or 3).")
    parser.add_argument("--crf", type=int, default=None, help="Override final H.264 CRF quality (lower = higher quality).")
    parser.add_argument("--preset", type=str, default=None, help="Override final H.264 speed preset.")


def _extract_overrides(args: argparse.Namespace) -> dict[str, Any]:
    keys = [
        "name",
        "output_dir",
        "width",
        "height",
        "fps",
        "duration",
        "seed",
        "palette",
        "complexity",
        "crf",
        "preset",
    ]
    return {k: getattr(args, k) for k in keys if hasattr(args, k) and getattr(args, k) is not None}


def _progress_printer(label: str):
    def _callback(done: int, total: int, elapsed: float) -> None:
        pct = (done / total) * 100.0
        print(f"  [{label}] {done}/{total} frames ({pct:5.1f}%) - {elapsed:.1f}s", flush=True)

    return _callback


def _print_render_summary(res) -> None:
    print(f"Saved {res.mode} MP4 : {res.output_path}")
    if res.collision_avoided:
        print("  (Existing file preserved: automatically chose a unique numbered filename.)")
    print(
        f"  Specs: {res.width}x{res.height}, {res.fps} fps, {res.duration_seconds:.2f}s "
        f"({res.frame_count} frames), seed={res.seed}, palette={res.palette}, time={res.elapsed_seconds:.1f}s"
    )
    print(
        f"  Pre-encode loop continuity (RGB mean abs diff): "
        f"seam={res.seam_mean_abs_diff:.2f}, normal step={res.step_mean_abs_diff:.2f}"
    )


def _cmd_check_env() -> int:
    print(f"Microstock Engine v{__version__}")
    print(f"Python executable : {sys.executable}")
    print(f"Python version    : {sys.version.split()[0]}")
    print(f"Default config    : {default_config_path()}")
    print("")
    print("Runtime & encoder availability (read-only check):")
    for pkg in ("numpy", "av", "PIL"):
        status = "available" if importlib.util.find_spec(pkg) is not None else "NOT installed"
        print(f"  Python `{pkg}`: {status}")
    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        print(f"  CLI `{tool}`  : {path if path else 'NOT found on PATH'}")
    return 0


def _cmd_preview(cfg: EngineConfig) -> int:
    print("Rendering low-resolution preview MP4...")
    res = render_video(cfg, mode="preview", progress_callback=_progress_printer("preview"))
    _print_render_summary(res)
    report = validate_video(res.output_path, expected=cfg.preview)
    report_path = write_validation_report(report, cfg.output_dir)
    print("")
    print(format_validation_report(report))
    print(f"\nValidation JSON saved: {report_path}")
    return 0 if report.overall_status != "FAIL" else 1


def _cmd_final(cfg: EngineConfig) -> int:
    print("Rendering final MP4...")
    res = render_video(cfg, mode="final", progress_callback=_progress_printer("final"))
    _print_render_summary(res)

    meta = write_metadata_draft(cfg, render_result=res)
    print(f"Saved metadata JSON: {meta.json_path}")
    print(f"Saved metadata MD  : {meta.markdown_path}")

    report = validate_video(res.output_path, expected=cfg.final)
    report_path = write_validation_report(report, cfg.output_dir)
    print("")
    print(format_validation_report(report))
    print(f"\nValidation JSON saved: {report_path}")
    return 0 if report.overall_status != "FAIL" else 1


def _cmd_run(cfg: EngineConfig) -> int:
    print("Step 1/4: Rendering fast preview MP4...")
    preview_res = render_video(cfg, mode="preview", progress_callback=_progress_printer("preview"))
    _print_render_summary(preview_res)

    print("\nStep 2/4: Rendering final MP4...")
    final_res = render_video(cfg, mode="final", progress_callback=_progress_printer("final"))
    _print_render_summary(final_res)

    print("\nStep 3/4: Writing metadata draft (JSON + Markdown)...")
    meta = write_metadata_draft(cfg, render_result=final_res)
    print(f"Saved metadata JSON: {meta.json_path}")
    print(f"Saved metadata MD  : {meta.markdown_path}")

    print("\nStep 4/4: Validating preview and final MP4 outputs...")
    preview_report = validate_video(preview_res.output_path, expected=cfg.preview)
    preview_report_path = write_validation_report(preview_report, cfg.output_dir)
    final_report = validate_video(final_res.output_path, expected=cfg.final)
    final_report_path = write_validation_report(final_report, cfg.output_dir)

    print("")
    print(format_validation_report(final_report))
    print(f"\nPreview validation JSON: {preview_report_path} ({preview_report.overall_status})")
    print(f"Final validation JSON  : {final_report_path} ({final_report.overall_status})")

    failed = preview_report.overall_status == "FAIL" or final_report.overall_status == "FAIL"
    return 1 if failed else 0


def _cmd_metadata(cfg: EngineConfig) -> int:
    meta = write_metadata_draft(cfg, render_result=None)
    print(f"Saved metadata JSON: {meta.json_path}")
    print(f"Saved metadata MD  : {meta.markdown_path}")
    if meta.collision_avoided:
        print("  (Existing file preserved: automatically chose a unique numbered filename.)")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    video_path: Path = args.video
    expected = None
    output_dir = Path("output")

    if args.profile in {"preview", "final"}:
        cfg = load_config(args.config, overrides=_extract_overrides(args))
        expected = cfg.preview if args.profile == "preview" else cfg.final
        output_dir = cfg.output_dir
    elif args.config is not None:
        cfg = load_config(args.config, overrides=_extract_overrides(args))
        output_dir = cfg.output_dir

    report = validate_video(video_path, expected=expected)
    print(format_validation_report(report))
    if args.save_report:
        report_path = write_validation_report(report, output_dir)
        print(f"\nValidation JSON saved: {report_path}")
    return 0 if report.overall_status != "FAIL" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="microstock-engine",
        description="Local procedural seamless-loop abstract gradient video MVP.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Generate preview MP4, final MP4, metadata draft, and validation report.")
    _add_common_override_args(p_run)

    p_prev = sub.add_parser("preview", help="Generate only the fast low-resolution preview MP4 and validate it.")
    _add_common_override_args(p_prev)

    p_fin = sub.add_parser("final", help="Generate the final MP4, metadata draft, and validation report.")
    _add_common_override_args(p_fin)

    p_meta = sub.add_parser("metadata", help="Generate a metadata draft (JSON + Markdown) from config settings.")
    _add_common_override_args(p_meta)

    p_val = sub.add_parser("validate", help="Validate an existing MP4 video file.")
    p_val.add_argument("video", type=Path, help="Path to the MP4 file to validate.")
    p_val.add_argument(
        "--profile",
        choices=["none", "preview", "final"],
        default="none",
        help="Optional config profile to compare dimensions/FPS/duration against.",
    )
    p_val.add_argument(
        "--save-report",
        action="store_true",
        help="Also save the validation report JSON into output/metadata/.",
    )
    _add_common_override_args(p_val)

    sub.add_parser("check-env", help="Inspect available Python packages and encoder/probe tools.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "check-env":
            return _cmd_check_env()
        if args.command == "validate":
            return _cmd_validate(args)

        cfg = load_config(args.config, overrides=_extract_overrides(args))
        if args.command == "run":
            return _cmd_run(cfg)
        if args.command == "preview":
            return _cmd_preview(cfg)
        if args.command == "final":
            return _cmd_final(cfg)
        if args.command == "metadata":
            return _cmd_metadata(cfg)
    except (ConfigError, DependencyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nCancelled by user. Any temporary files were cleaned up.", file=sys.stderr)
        return 130

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
