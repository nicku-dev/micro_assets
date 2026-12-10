# Microstock Engine — Master Specification

## Product Vision
Local, single-user visual dashboard application that manages the complete commercial microstock motion/video workflow:

`IDEA RESEARCH -> IDEA SELECTION -> CREATIVE BRIEF -> PRODUCTION -> VIDEO RENDERING -> QUALITY CONTROL -> METADATA GENERATION -> HUMAN REVIEW -> APPROVED ASSET -> MANUAL MARKETPLACE UPLOAD`

Human review and marketplace upload remain **100% manual**. The application never uploads, publishes, or submits assets automatically, and never claims guaranteed marketplace acceptance or verified sales data from AI recommendations.

## Fixed Product Decisions
- **Operating mode:** Visual Dashboard (Next.js, TypeScript, Tailwind CSS, shadcn/ui).
- **Backend:** Python (FastAPI, Pydantic, SQLAlchemy, Alembic).
- **Database:** SQLite (`data/database/microstock.db`) with 17 relational entities, UUID PKs, foreign keys, indexes, and Alembic migrations. Media files are stored on disk under `data/assets/*`, never as SQLite BLOBs.
- **Video engine:** Remotion (`engines/remotion/`), with optional future Blender (`engines/blender/`) and legacy procedural Python CLI (`src/microstock_engine/`).
- **Video processing & QC:** FFmpeg and FFprobe (Technical QC strictly separated from Visual QC).
- **Background execution:** Python worker with DB-backed job queue, progress tracking, retry, and cancellation.
- **AI integration:** Provider-independent adapter architecture; full manual operation works without AI credentials; secrets stay outside frontend code.
- **Initial marketplaces:** Adobe Stock and Pond5 (manual tracking only).
- **Deployment:** Local cross-platform (Windows PC `scripts/*.ps1` & macOS MacBook Air via GitHub sync), no Docker required.

## Implementation Phases
- **Phase 0:** Environment inspection (read-only) — completed.
- **Phase 1:** Foundation (monorepo structure, backend, 17 models, Alembic migration, health check, Next.js + shadcn/ui dashboard foundation).
- **Phase 2:** Dashboard (11-item sidebar navigation, real DB statistics, empty/loading/error states).
- **Phase 3:** Research (manual & AI-assisted research, Idea Library, Creative Briefs).
- **Phase 4:** Production (Remotion integration, first abstract gradient template, render jobs, worker queue, progress tracking).
- **Phase 5:** QC & Metadata (FFprobe technical QC, preview generation, editable metadata drafts).
- **Phase 6:** Review Center (video preview, QC report, approve/reject/request revision with required notes, version history, state machine rules).
- **Phase 7:** Asset Library, Marketplace Manager (manual upload tracking), Sales entry & Analytics.
- **Phase 8:** Finalization (automated tests, backup scripts, Windows scripts, documentation, final verification).

## Legacy CLI MVP
The original v0.1.0 procedural CLI (`src/microstock_engine/`, `config.example.toml`) is preserved intact for quick local rendering and reference.
