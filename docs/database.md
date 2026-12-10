# Microstock Engine — Database Schema

SQLite database stored locally at `data/database/microstock.db` (ignored by Git) with `PRAGMA foreign_keys=ON`, UUID primary keys (`String(36)`), indexes, and UTC `created_at`/`updated_at` timestamps. Schema migrations are managed by Alembic (`apps/api/alembic/`).

## Migration History
- `8cd171fb0665_initial_schema_17_tables.py` — Initial schema creating all 17 core tables.
- `bb0c575b4b0a_phase7_marketplace_operations_fields.py` — Additive Phase 7 migration extending `upload_records` (`asset_id`, `marketplace`, `review_date`, `acceptance_date`, `rejection_reason`, `rejection_category`) and `sales_records` (`asset_id`, `marketplace`, `reporting_period`, `is_deleted`) without creating duplicate tables or dropping existing data.

## Core Entities (17 Tables)
1. `ideas` — Manual and AI-researched stock motion concepts.
2. `research_reports` — Manual and AI-assisted research outputs with non-sales disclaimer.
3. `keywords` — Normalized keyword catalog.
4. `idea_keywords` — Many-to-many join between `ideas` and `keywords`.
5. `creative_briefs` — Visual style, palette, motion type, resolution, FPS, duration, loop spec.
6. `templates` — Registered motion templates (default: `abstract-gradient-remotion`).
7. `assets` — Logical stock asset record with current state and `current_version_number`.
8. `asset_versions` — Immutable per-render version history (`v1`, `v2`, ...) storing disk paths (`source_path`, `working_path`, `rendered_path`, `preview_path`, `approved_path`, `thumbnail_path`) — never BLOBs.
9. `production_jobs` — Persistent DB-backed render job queue with progress, retry count, and log path.
10. `qc_reports` — FFprobe Technical QC results (`technical_status`) separated from manual Visual QC (`visual_status`).
11. `metadata` — Editable per-version metadata drafts (`title`, `description`, `keywords`, `marketplace_metadata` for Adobe Stock & Pond5, `technical_properties`, `status`).
12. `reviews` — Immutable human review decisions (`approved`, `rejected`, `revision_required`) tied to exact `asset_version_id` and `qc_report_id`, with `notes`, `reviewer`, and `reviewed_at`.
13. `marketplace_accounts` — Manual marketplace tracking accounts (Phase 7).
14. `upload_records` — Manual upload records linked to approved `asset_version_id` (Phase 7).
15. `sales_records` — Manually entered sales and revenue records (Phase 7).
16. `activity_logs` — Audit log of all create/update/render/QC/review actions.
17. `app_settings` — Local application key-value settings.

