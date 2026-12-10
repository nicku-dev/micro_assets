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
- [x] **Feature Extension — Dynamic Motion Template Studio & Neon Wireframe Wave:**
  - Komposisi Remotion baru `NeonWireframeWave` (`engines/remotion/src/compositions/NeonWireframeWave.tsx`) dengan 22 parameter dinamis, loop matematis periodik berbasis seed, dan palet deep navy + neon magenta/violet/cyan (`AbstractGradient` tetap utuh).
  - Centralized Template Registry (`apps/api/app/services/template_registry.py`), validator schema dinamis, trusted-composition guard, preset storage (di `app_settings` sehingga 17 tabel tetap utuh), dan live Remotion still preview (`POST /api/templates/{id}/preview`).
  - Reusable `DynamicTemplateForm` + Motion Template Studio UI (`/templates`) lengkap dengan search/filter, Add Template aman, preview frame, Reset Defaults, Save/Load/Delete Presets, dan Submit Render Job langsung ke Production Queue.
  - Komposisi Remotion ketiga **`PlexusSilhouette`** (`plexus-silhouette`, `engines/remotion/src/compositions/PlexusSilhouette.tsx` + `plexusShapes.ts`): triangulasi Delaunay pure TypeScript + 5 siluet original Natal & Tahun Baru (`stag_head`, `leaping_deer`, `christmas_tree`, `snowflake`, `champagne_toast`) + `custom_polygon`, partikel segitiga melayang, loop matematis periodik, dan teks opsional.
  - **Verifikasi:** `pytest -v` (**23/23 passed**), real Remotion renders (`NeonWireframeWave` & `PlexusSilhouette` dark/light previews + MP4), `npm run lint` (**0 errors**), `tsc --noEmit` (**0 errors**), `npm run build` (**19/19 routes**).

## Sync Instructions (PC Windows)
```powershell
git pull --ff-only
.\scripts\setup.ps1
.\scripts\start.ps1
```
