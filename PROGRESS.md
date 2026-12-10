# Project Progress & Cross-Device Handoff

Dokumen ini menjadi catatan sinkronisasi antara **PC Windows** dan **MacBook Air (macOS)**.
Setiap selesai task/phase, perbarui file ini lalu `git commit` dan `git push` ke GitHub.

---

## Current Status
- **Stage:** **Phase 6 — Review Center & Human Approval Workflow** selesai dan terverifikasi penuh di MacBook Air (macOS).
- **Repository:** https://github.com/nicku-dev/micro_assets
- **Last updated:** 2026-12-10
- **Environment:** Python 3.12 (`.venv`), Node.js v25.9.0, npm 11.12.1, Remotion 4 + Chrome Headless Shell, FFmpeg/FFprobe 9.0.2, SQLite + Alembic.

## Completed
### Legacy MVP v0.1.0 (Preserved)
- [x] CLI prosedural Python `src/microstock_engine/` tetap dipertahankan utuh.
- [x] Konfigurasi Antigravity IDE lintas platform: `micro_assets.code-workspace`, `.vscode/launch.json`, dan `.vscode/tasks.json`.

### Phase 0 – Phase 5
- [x] Phase 0: Environment inspection (read-only).
- [x] Phase 1: Monorepo structure, 17 SQLite models + Alembic migration, FastAPI `/api/health`, Next.js 16 + Tailwind v4 + `shadcn/ui`.
- [x] Phase 2: Real SQLite Overview API (`GET /api/dashboard/overview`), SaaS sidebar 11 menu, dark/light theme.
- [x] Phase 3: Provider-independent AI research adapter, Ideas/Research/Briefs API & UI.
- [x] Phase 4: Remotion `AbstractGradient` template, safe render runners, DB-backed worker queue, Template Library & Production Queue UI.
- [x] Phase 5: FFprobe Technical QC, FFmpeg preview/thumbnail generation, Metadata Studio drafts (Adobe Stock & Pond5), safe local `/api/media` streaming.

### Phase 6 — Review Center & Human Approval Workflow
- [x] Server-side Review service layer (`apps/api/app/services/review_service.py`) menegakkan seluruh 12 aturan bisnis approval secara transaksional (tanpa migrasi DB baru; memanfaatkan 17 tabel eksisting).
- [x] REST API Review Center (`apps/api/app/routers/reviews.py`): `/api/reviews/queue`, `/api/reviews/versions/{id}`, `/api/reviews/assets/{id}/versions`, `approve`, `reject`, `request-revision`, `ready-to-upload` dengan status error `404`/`409`/`422` yang konsisten.
- [x] UI **Review Queue** (`/review`) dengan thumbnail, search, status/QC filters, sort, pagination, empty/loading/error states.
- [x] UI **Review Detail** (`/review/[versionId]`) dengan video preview besar (+ loop toggle & fallback graceful), Creative Brief, Technical QC vs Visual QC (manual), Metadata Studio editor (Adobe Stock & Pond5 + validation warnings), Version History, serta dialog konfirmasi Approve, Reject (wajib alasan), dan Request Revision (wajib catatan).
- [x] Dokumentasi diperbarui: `docs/architecture.md`, `docs/database.md`, `docs/user_guide.md`.
- [x] Verifikasi: `pytest -v` (17/17 passed), `npm run lint` (0 errors, 0 warnings), `tsc --noEmit` (0 errors), dan `npm run build` lulus.

## Next Steps (Phase 7 — Asset Library, Marketplace & Analytics — Menunggu Persetujuan)
1. Bangun **Asset Library** (`/assets`) untuk jelajah aset terversi, ekspor paket siap upload manual (`data/exports/`), dan inspeksi riwayat lengkap.
2. Bangun **Marketplace Manager** (`/marketplace`) untuk pencatatan upload manual ke Adobe Stock & Pond5 (hanya versi `APPROVED`/`READY_TO_UPLOAD`).
3. Bangun **Analytics** (`/analytics`) untuk metrik produksi real + input manual sales & revenue.
