# Project Progress & Cross-Device Handoff

Dokumen ini menjadi catatan sinkronisasi antara **PC Windows** dan **MacBook Air (macOS)**.

---

## Current Status
- **Stage:** **ALL PHASES (Phase 0 – Phase 8) COMPLETE & VERIFIED** di MacBook Air (macOS), siap dijalankan di PC Windows maupun macOS.
- **Repository:** https://github.com/nicku-dev/micro_assets
- **Last updated:** 2026-12-10
- **Alembic Revision:** `bb0c575b4b0a (head)` (17 tabel utuh).

## Completed Phases
- [x] **Phase 0 — Environment Inspection:** Inspeksi read-only dependensi & disk.
- [x] **Phase 1 — Foundation:** Struktur monorepo, 17 model SQLAlchemy + Alembic, FastAPI `/api/health`, Next.js 16 + Tailwind v4 + `shadcn/ui`, `launch.json`/`tasks.json`.
- [x] **Phase 2 — Dashboard:** Live SQLite Overview API, SaaS sidebar, dark/light theme.
- [x] **Phase 3 — Research:** Provider-independent AI adapter, Ideas/Research/Briefs API & UI.
- [x] **Phase 4 — Production:** Remotion `AbstractGradient` template, safe render runners, DB-backed worker queue, Template Library & Production Queue UI (smoke render Remotion terverifikasi).
- [x] **Phase 5 — QC & Metadata:** FFprobe Technical QC, FFmpeg preview/thumbnail, Metadata Studio drafts (Adobe Stock & Pond5), safe local `/api/media` streaming.
- [x] **Phase 6 — Review Center:** Review Queue & Detail UI, 12-rule server-side approval workflow, Version History, docs.
- [x] **Phase 7 — Marketplace Operations & Performance Tracking:** Migrasi aditif `bb0c575b4b0a`, 12-rule marketplace service, 16 API, 5 halaman Marketplace UI, pemisahan mata uang ketat.
- [x] **Phase 8 — Finalization:**
  - **Asset Library** (`/assets`) + API `/api/assets` & ekspor paket `.zip` siap upload manual (`/api/assets/versions/{id}/export`, hanya versi approved).
  - **SQLite Online Backup** (`scripts/backup_db.py`, `/api/system/backup`, `/api/system/backups`, dan panel **Create Backup Now** di `/settings`) dengan `PRAGMA integrity_check`.
  - **Skrip Operasional Windows** (`scripts/setup.ps1`, `scripts/start.ps1`, `scripts/stop.ps1`, `scripts/backup.ps1` — tanpa Docker, tanpa hak admin).
  - **Final Documentation** (`README.md`, `docs/architecture.md`, `docs/database.md`, `docs/user_guide.md`).
  - **Final Verification:** `pytest -v` (**21/21 passed**), `npm run lint` (**0 errors, 0 warnings**), `tsc --noEmit` (**0 errors**), `npm run build` (**19/19 routes**).

## Sync Instructions (PC Windows)
```powershell
git pull --ff-only
.\scripts\setup.ps1
.\scripts\start.ps1
```
