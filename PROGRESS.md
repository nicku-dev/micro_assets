# Project Progress & Cross-Device Handoff

Dokumen ini menjadi catatan sinkronisasi antara **PC Windows** dan **MacBook Air (macOS)**.
Setiap selesai task/phase, perbarui file ini lalu `git commit` dan `git push` ke GitHub.

---

## Current Status
- **Stage:** **Phase 3 — Research** selesai dan terverifikasi di MacBook Air (macOS).
- **Repository:** https://github.com/nicku-dev/micro_assets
- **Last updated:** 2026-12-10
- **Environment:** Python 3.12 (`.venv`), Node.js v25.9.0, npm 11.12.1, FFmpeg/FFprobe 9.0.2, SQLite + Alembic.

## Completed
### Legacy MVP v0.1.0 (Preserved)
- [x] CLI prosedural Python `src/microstock_engine/` (`run`, `preview`, `final`, `metadata`, `validate`, `check-env`) tetap dipertahankan utuh.
- [x] Konfigurasi Antigravity IDE lintas platform: `micro_assets.code-workspace`, `.vscode/launch.json` (`F5 → Full-Stack`), dan `.vscode/tasks.json`.

### Phase 0 — Environment Inspection
- [x] Inspeksi read-only Python 3.11/3.12, Node.js, npm, Git, FFmpeg, FFprobe, dan disk space.

### Phase 1 — Foundation
- [x] Monorepo structure, `.gitignore`, `.env.example`, `pyproject.toml`, `SPEC.md`, `AGENTS.md`.
- [x] 17 model SQLAlchemy + Alembic initial migration (`8cd171fb0665_initial_schema_17_tables.py`).
- [x] FastAPI app + `GET /api/health` + Next.js 16 + Tailwind v4 + `shadcn/ui`.

### Phase 2 — Dashboard
- [x] Endpoint `GET /api/dashboard/overview` dengan 8 KPI real dari SQLite + `activity_logs`.
- [x] Layout SaaS Dashboard dengan sidebar 11 menu, mobile drawer, dark/light theme toggle, dan halaman Overview.

### Phase 3 — Research
- [x] Provider-independent AI research adapter (`services/research/provider.py`) dengan `LocalHeuristicResearchProvider` (default offline tanpa API key) dan `OpenAICompatibleResearchProvider` (opsional via `.env`), selalu menyertakan disclaimer bahwa rekomendasi bukan data penjualan terverifikasi.
- [x] REST API CRUD (`apps/api/app/routers/research.py`): `/api/ideas`, `/api/research/provider-status`, `/api/research/reports`, `/api/research/manual`, `/api/research/ai-assist`, `/api/briefs` — dengan auto-upsert `keywords`/`idea_keywords`, validasi dimensi genap untuk H.264, dan pencatatan otomatis ke `activity_logs`.
- [x] UI interaktif penuh:
  - **Idea Research** (`/research`) — mode Manual Input & AI-Assisted + tombol 1-klik "Save as Idea" + riwayat laporan riset.
  - **Idea Library** (`/ideas`) — search, filter (status, priority, selection), pagination, toggle Select/Deselect, ubah prioritas, dan shortcut ke Creative Brief.
  - **Creative Briefs** (`/briefs`) — form lengkap (concept, visual style, color palette dengan swatch, motion type, preset resolusi 1080p/4K/Vertical, FPS, durasi, aspect ratio, loop, format) + daftar brief tersimpan.
- [x] Verifikasi: `pytest -v` (11/11 passed) dan `npm run build` di `apps/dashboard/` lulus tanpa error.

## Next Steps (Phase 4 — Production)
1. Setup `engines/remotion/` (Remotion + React) dengan template original pertama **Abstract Gradient Motion** yang seamless loop dan dapat dikonfigurasi parameternya.
2. Bangun REST API untuk **Templates** (`/api/templates`) dan **Production Jobs** (`/api/production/jobs`: create, list, cancel, retry, view logs) dengan pencegahan duplikasi job dan auto-versioning `asset_versions`.
3. Bangun Python background worker (`services/worker/`) untuk memproses antrean job berbasis SQLite secara persisten dengan progress tracking dan penyimpanan file di `data/assets/rendered/` + `data/logs/`.
4. Bangun UI interaktif untuk **Template Library** (`/templates`) dan **Production Queue** (`/production`).
