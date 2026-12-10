# Microstock Engine — Architecture

## Overview
Microstock Engine is a local, single-user full-stack application separating frontend dashboard, REST API, domain services, background worker queue, and video rendering engines:

- **Frontend (`apps/dashboard/`)**: Next.js 16 (App Router), TypeScript, Tailwind CSS v4, shadcn/ui.
- **Backend API (`apps/api/`)**: FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic migrations.
- **Domain Services (`apps/api/app/services/`, `services/`)**:
  - `services/research/`: Provider-independent AI research adapter (`LocalHeuristicResearchProvider`, optional `OpenAICompatibleResearchProvider`).
  - `services/production/`: Safe subprocess renderers for Remotion and Python procedural fallback.
  - `services/worker/`: Persistent SQLite-backed job queue worker (`queue_worker.py`).
  - `services/quality_control/`: FFprobe Technical QC & FFmpeg preview/thumbnail generation (`qc_runner.py`, `pipeline.py`).
  - `services/metadata/`: Factual draft metadata generator for Adobe Stock & Pond5 (`generator.py`).
  - `apps/api/app/services/review_service.py`: Transactional server-side Review Center & Human Approval Workflow enforcing all 12 approval business rules.
- **Video Engines (`engines/`)**: Remotion 4 (`engines/remotion/`) with the original `AbstractGradient` seamless-loop composition.
- **Shared Contracts (`shared/enums/workflow.py`)**: Canonical Asset Workflow state machine and domain enums.

## Phase 6 — Review Center & Approval APIs

All Review Center endpoints reuse existing QC (`/api/qc/*`), Metadata Studio (`/api/metadata/*`), and safe Media Streaming (`/api/media/{kind}/{filename}`) APIs without duplication:

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/reviews/queue` | `GET` | Paginated, searchable, filterable, sortable list of asset versions (default `NEEDS_REVIEW`) |
| `/api/reviews/versions/{version_id}` | `GET` | Full review detail: video/preview URLs, Creative Brief, Technical/Visual QC, Metadata + validation warnings, `can_approve` + block reasons, review records, and complete asset `version_history` |
| `/api/reviews/assets/{asset_id}/versions` | `GET` | Complete version history for an asset |
| `/api/reviews/versions/{version_id}/approve` | `POST` | Approve exact version (`404` missing, `409` invalid state or QC failed, `422` invalid metadata); copies render to `data/assets/approved/` without touching source/rendered files |
| `/api/reviews/versions/{version_id}/reject` | `POST` | Reject exact version (`422` if reason missing/too short, `409` invalid state) |
| `/api/reviews/versions/{version_id}/request-revision` | `POST` | Request revision for exact version (`422` if note missing/too short, `409` invalid state) |
| `/api/reviews/versions/{version_id}/ready-to-upload` | `POST` | Transition `APPROVED -> READY_TO_UPLOAD` (`409` for rejected or unapproved versions) |

## Approval Business Rules (Server-Side Enforced)
1. Only the exact `asset_version_id` being reviewed can be decided.
2. Technical QC (`qc_reports.technical_status`) must be `passed`.
3. Metadata (`metadata`) must pass basic validation (non-empty title & description, non-empty deduplicated keywords, valid marketplace metadata object).
4. Approval creates an immutable `reviews` record with UTC `reviewed_at` and `qc_report_id`.
5. Visual QC (`qc_reports.visual_status`) is never automatically set to `passed`.
6. Newly rendered versions create a new `asset_versions` row (`v2`, `v3`, ...) and never inherit a previous version's approval.
7. Reject requires a non-empty reason; Request Revision requires a non-empty note.
8. Rejected versions cannot become `READY_TO_UPLOAD`; only `APPROVED` versions can.
9. Every decision writes an audit entry to `activity_logs` inside the same database transaction.

## Phase 7 — Marketplace Operations & Performance Tracking APIs

Implemented in `apps/api/app/services/marketplace_service.py` and `apps/api/app/routers/marketplace.py`. All operations are strictly **manual-entry** (no automated uploads, no scraping, no fabricated exchange rates):

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/marketplace/approved-versions` | `GET` | List approved asset versions eligible for manual submission |
| `/api/marketplace/submissions` | `GET`, `POST` | List/filter/paginate submissions; create `READY` submission for `ADOBE_STOCK` or `POND5` |
| `/api/marketplace/submissions/{id}` | `GET`, `PATCH` | Full submission detail (approval info, audit timeline, performance history); update status (`IN_REVIEW`/`WITHDRAWN`), item ID, notes, or rejection category |
| `/api/marketplace/submissions/{id}/submit` | `POST` | Transition `READY -> SUBMITTED` with manual upload date & optional item ID |
| `/api/marketplace/submissions/{id}/accept` | `POST` | Transition `SUBMITTED`/`IN_REVIEW -> ACCEPTED` |
| `/api/marketplace/submissions/{id}/reject` | `POST` | Transition `SUBMITTED`/`IN_REVIEW -> REJECTED` with mandatory `rejection_reason` & `rejection_category` |
| `/api/marketplace/performance` | `GET`, `POST` | List/filter manual performance records; log new reporting period (blocks duplicates on POST) |
| `/api/marketplace/performance/{id}` | `PATCH`, `DELETE` | Explicitly edit or soft-delete (`is_deleted=True`) a performance record with audit trail |
| `/api/marketplace/analytics/overview` | `GET` | Submission totals, acceptance/rejection rates, downloads, per-currency revenue, period trends, top assets |
| `/api/marketplace/analytics/marketplaces` | `GET` | Independent Adobe Stock vs Pond5 comparison |
| `/api/marketplace/analytics/categories` | `GET` | Performance breakdown by asset category |
| `/api/marketplace/analytics/rejections` | `GET` | Rejection distribution by structured category and marketplace |

