# Project Progress & Cross-Device Handoff

Dokumen ini menjadi catatan sinkronisasi antara **PC Windows** dan **MacBook Air (macOS)**.
Setiap selesai task/phase, perbarui file ini lalu `git commit` dan `git push` ke GitHub.

---

## Current Status
- **Stage:** **Phase 4 — Production** selesai dan terverifikasi penuh (termasuk real Remotion MP4 render) di MacBook Air (macOS).
- **Repository:** https://github.com/nicku-dev/micro_assets
- **Last updated:** 2026-12-10
- **Environment:** Python 3.12 (`.venv`), Node.js v25.9.0, npm 11.12.1, Remotion 4 + Chrome Headless Shell, FFmpeg/FFprobe 9.0.2, SQLite + Alembic.

## Completed
### Legacy MVP v0.1.0 (Preserved)
- [x] CLI prosedural Python `src/microstock_engine/` tetap dipertahankan utuh.
- [x] Konfigurasi Antigravity IDE lintas platform: `micro_assets.code-workspace`, `.vscode/launch.json` (`F5 → Full-Stack`), dan `.vscode/tasks.json`.

### Phase 0 – Phase 3
- [x] Phase 0: Environment inspection (read-only).
- [x] Phase 1: Monorepo structure, 17 SQLite models + Alembic migration, FastAPI `/api/health`, Next.js 16 + Tailwind v4 + `shadcn/ui`.
- [x] Phase 2: Real SQLite Overview API (`GET /api/dashboard/overview`), SaaS sidebar 11 menu, dark/light theme.
- [x] Phase 3: Provider-independent AI research adapter, Ideas/Research/Briefs API, dan UI interaktif Idea Research, Idea Library, Creative Briefs.

### Phase 4 — Production
- [x] Proyek Remotion di `engines/remotion/` lengkap dengan template original pertama **Abstract Gradient Motion** (`AbstractGradient.tsx`, seamless loop berbasis harmonik periodik `2*pi*frame/durationInFrames`, tanpa aset pihak ketiga).
- [x] Safe render runners di `services/production/renderer.py` mendukung **Remotion** (`npx remotion render` dengan parsing progress & log persisten) dan **Python Procedural** (`numpy` + `av` fallback).
- [x] Persistent DB-backed background worker queue (`services/worker/queue_worker.py`) dengan auto-start non-duplikat, tracking progress, cancel, retry (menciptakan versi baru `v1`, `v2`, ... tanpa menghapus versi lama), dan penyimpanan file di `data/assets/rendered/` + `data/logs/`.
- [x] REST API (`apps/api/app/routers/production.py`): `/api/templates` (auto-seed default template), `/api/production/jobs` (create, list, cancel, retry, view logs, guard anti-duplikasi job 409).
- [x] UI interaktif **Template Library** (`/templates`) dan **Production Queue** (`/production`) dengan live auto-polling progress bar, cancel, retry, dan log viewer.
- [x] Verifikasi: `pytest -v` (12/12 passed), `npm run build` lulus tanpa error, dan smoke test render Remotion nyata menghasilkan MP4 H.264 `yuv420p` valid (`65,981 bytes`).

## Next Steps (Phase 5 — QC & Metadata)
1. Bangun `services/quality_control/` menggunakan FFprobe & FFmpeg untuk Technical QC (eksistensi, readability, durasi, resolusi, FPS, codec, container, ukuran file, audio stream) serta generasi preview rendah-resolusi (`data/assets/preview/`) & thumbnail (`data/thumbnails/`), dengan pemisahan tegas antara Technical QC dan Visual QC.
2. Otomatis jalankan Technical QC setelah worker selesai render (transisi `QC -> NEEDS_REVIEW` bila lulus atau `QC -> FAILED` bila gagal) + endpoint manual re-run QC.
3. Bangun `services/metadata/` dan REST API Metadata Studio (`/api/metadata`) untuk generate & edit draft metadata (title, description, keywords, marketplace-specific metadata Adobe Stock & Pond5), tetap berstatus `draft` sampai direview.
4. Tambahkan unit & integration tests Phase 5.
