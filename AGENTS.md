# Agent Instructions — Microstock Engine

## Project intent
This repository hosts **Microstock Engine**, a local full-stack application (Next.js + FastAPI + SQLite + Remotion + FFmpeg/FFprobe) for researching, planning, generating, validating, reviewing, and managing original commercial stock motion/video assets. The original v0.1.0 Python procedural CLI (`src/microstock_engine/`) is preserved alongside the full-stack architecture. Human review and marketplace uploads are always manual.

## Read first
Before making changes, read `SPEC.md`, `PROGRESS.md`, and `README.md` if present. Inspect the project tree and relevant existing files. Never assume the project is empty. Summarize the current state before proposing edits.

## Scope and safety
- Work only inside the user's selected project directory.
- Do not change Windows/macOS system settings, repair OS, change/install GPU or display drivers, or touch unrelated Odoo installations, databases, servers, or other projects.
- Do not install Python, Node, packages, codecs, or command-line tools without explicit user approval. First inspect what is already available and explain the least disruptive option.
- Never hardcode API keys or expose secrets to frontend code. Keep `.env` out of Git.
- Never upload, publish, or submit renders to any marketplace. Marketplace upload and review remain manual.
- Do not claim marketplace acceptance, legal clearance, visual/seamless-loop validation without a real validation method, or represent AI suggestions as verified sales data.
- Preserve existing files and version history. Never automatically delete source files.
- Keep all generated media, SQLite databases, logs, and temporary files in project-owned `data/` or `output/` locations ignored by `.gitignore`.

## Architecture & quality principles
- Keep all code cross-platform (Windows PC & macOS MacBook Air): use `pathlib.Path`, UTF-8 encoding, and LF line endings.
- Maintain clear separation across `apps/dashboard/`, `apps/api/`, `services/`, `engines/`, and `shared/`.
- Enforce the canonical Asset Workflow state machine (no approval without passing technical QC; approval applies to a specific `asset_version`; every new render creates a new version requiring QC and review).
- All UI controls must perform real actions backed by real database state; never display fake statistics or decorative buttons.
- Do not silently skip failed tests; do not claim a feature works unless verified.

## Cross-device Git sync workflow (Windows PC <-> macOS MacBook Air)
The user develops across a Windows PC and a macOS MacBook Air via GitHub (`nicku-dev/micro_assets`).
- **Start of session**: Check `git status` and pull latest changes (`git pull --ff-only`) if a remote is configured and working tree is clean, then read `PROGRESS.md`.
- **End of every completed task / phase**:
  1. Update `PROGRESS.md` with what was finished, verification performed, and concrete next steps.
  2. Never commit generated videos (`data/assets/`, `output/`), SQLite databases (`data/database/*.db`), logs (`data/logs/`), `.env`, `node_modules/`, `.next/`, or `.venv/`.
  3. Stage source/doc changes, create a clear commit message, and push to GitHub (`git push`) so the user can resume seamlessly on the other device.
