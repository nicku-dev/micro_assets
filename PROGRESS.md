# Project Progress & Cross-Device Handoff

Dokumen ini menjadi catatan sinkronisasi antara **PC Windows** dan **MacBook Air (macOS)**.
Setiap selesai task/phase, perbarui file ini lalu `git commit` dan `git push` ke GitHub.

---

## Current Status
- **Stage:** **Phase 5 — QC & Metadata** selesai dan terverifikasi penuh di MacBook Air (macOS).
- **Repository:** https://github.com/nicku-dev/micro_assets
- **Last updated:** 2026-12-10
- **Environment:** Python 3.12 (`.venv`), Node.js v25.9.0, npm 11.12.1, Remotion 4 + Chrome Headless Shell, FFmpeg/FFprobe 9.0.2, SQLite + Alembic.

## Completed
### Legacy MVP v0.1.0 (Preserved)
- [x] CLI prosedural Python `src/microstock_engine/` tetap dipertahankan utuh.
- [x] Konfigurasi Antigravity IDE lintas platform: `micro_assets.code-workspace`, `.vscode/launch.json` (`F5 → Full-Stack`), dan `.vscode/tasks.json`.

### Phase 0 – Phase 4
- [x] Phase 0: Environment inspection (read-only).
- [x] Phase 1: Monorepo structure, 17 SQLite models + Alembic migration, FastAPI `/api/health`, Next.js 16 + Tailwind v4 + `shadcn/ui`.
- [x] Phase 2: Real SQLite Overview API (`GET /api/dashboard/overview`), SaaS sidebar 11 menu, dark/light theme.
- [x] Phase 3: Provider-independent AI research adapter, Ideas/Research/Briefs API, dan UI interaktif Idea Research, Idea Library, Creative Briefs.
- [x] Phase 4: Remotion `AbstractGradient` template, safe render runners, DB-backed worker queue, Template Library & Production Queue UI.

### Phase 5 — QC & Metadata
- [x] Technical QC service (`services/quality_control/qc_runner.py`): verifikasi FFprobe (file existence, readability, duration, resolution, FPS, codec, container format, file size, audio stream) serta generasi video preview rendah-resolusi (`data/assets/preview/`) dan thumbnail JPEG (`data/thumbnails/`) menggunakan FFmpeg.
- [x] Pemisahan tegas antara **Technical QC** (`passed`/`failed`) dan **Visual QC** (`not_checked`, wajib review manusia).
- [x] Metadata Studio draft generator (`services/metadata/generator.py`): menyusun draft metadata faktual (title, description, keywords, properti teknis, serta blok marketplace **Adobe Stock** dan **Pond5**), selalu berstatus `draft` sampai direview.
- [x] Integrasi otomatis di worker (`services/quality_control/pipeline.py` + `services/worker/queue_worker.py`): setiap render sukses otomatis masuk Technical QC -> transisi ke `NEEDS_REVIEW` + draft metadata (atau `FAILED` bila QC gagal).
- [x] REST API (`apps/api/app/routers/qc_metadata.py`): `GET /api/qc/reports`, `POST /api/qc/versions/{version_id}/run`, `GET/PATCH /api/metadata/versions/{version_id}`, dan `GET /api/media/{kind}/{filename}` (dengan proteksi path traversal).
- [x] Verifikasi: `pytest -v` (13/13 passed) mencakup render nyata -> FFprobe QC -> FFmpeg preview/thumbnail -> Metadata Studio -> Media streaming.

## Next Steps (Phase 6 — Review Center)
1. Bangun REST API **Review Center** (`/api/reviews/*`) yang menegakkan seluruh aturan State Machine:
   - Tidak ada approval tanpa Technical QC `passed`.
   - Approval berlaku untuk `asset_version` spesifik dan menyalin file ter-render ke `data/assets/approved/` tanpa menghapus file sumber/render.
   - Reject & Request Revision mewajibkan catatan (`notes`).
   - Menampilkan riwayat lengkap semua versi (`asset_versions`) dan review sebelumnya.
2. Bangun UI **Review Center** (`/review`) dengan video player preview besar (mendukung mode loop), Creative Brief, laporan Technical QC, editor Metadata Studio langsung di tempat, tombol Approve / Reject / Request Revision, dan panel Version History.
3. Tambahkan integration tests Phase 6 & verifikasi build.
