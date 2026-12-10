# Microstock Engine

Aplikasi visual dashboard full-stack lokal untuk meriset, merencanakan, memproduksi, memvalidasi, meninjau, dan mengelola aset video motion/stock komersial original untuk **Adobe Stock** dan **Pond5**.

> **Penting:** Seluruh review visual, persetujuan akhir, dan upload ke marketplace bersifat **100% manual**. Aplikasi tidak pernah meng-upload otomatis, melakukan scraping, atau menyajikan data manual/AI sebagai data penjualan terverifikasi.

---

## Arsitektur & Stack
- **Frontend (`apps/dashboard/`)**: Next.js 16 (App Router), TypeScript, Tailwind CSS v4, `shadcn/ui`.
- **Backend (`apps/api/`)**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic.
- **Database**: SQLite (`data/database/microstock.db`) — 17 tabel relasional dengan UUID PK, foreign key constraints, indexes, dan migrasi Alembic (file video disimpan di disk pada `data/assets/`, bukan BLOB).
- **Video Engine**: Remotion 4 (`engines/remotion/`, template original `AbstractGradient` seamless loop) + fallback Python procedural (`src/microstock_engine/`).
- **Quality Control**: FFprobe (Technical QC) & FFmpeg (generasi preview MP4 & thumbnail JPEG), dipisahkan tegas dari Visual QC manual.
- **AI Research**: Arsitektur provider-independent (`services/research/`); bekerja 100% lokal tanpa API key melalui `local_heuristic`, atau opsional memakai provider eksternal via `.env`.

---

## Quick Start

### 1. Windows PC (PowerShell — Tanpa Docker & Tanpa Admin)
```powershell
# Setup pertama kali (buat .venv, migrasi SQLite, install dashboard & Remotion)
.\scripts\setup.ps1

# Jalankan API + Dashboard
.\scripts\start.ps1

# Backup SQLite online terverifikasi ke data/backups/
.\scripts\backup.ps1

# Hentikan API + Dashboard
.\scripts\stop.ps1
```

### 2. macOS (MacBook Air) / Antigravity IDE
1. Setup lokal (sekali saja):
   ```bash
   cp .env.example .env
   python3.12 -m venv .venv
   ./.venv/bin/python -m pip install -e ".[dev]"
   (cd apps/api && ../../.venv/bin/alembic upgrade head)
   (cd apps/dashboard && npm install)
   (cd engines/remotion && npm install)
   ```
2. Jalankan langsung dari **Antigravity IDE**:
   - Tekan **`F5`** → pilih **`Microstock Engine: Full-Stack (API + Dashboard)`**, atau
   - Tekan **`Cmd+Shift+B`** (macOS) / **`Ctrl+Shift+B`** (Windows).
3. Backup SQLite kapan saja:
   ```bash
   ./.venv/bin/python scripts/backup_db.py
   ```
   atau klik tombol **Create Backup Now** di halaman **Settings** (`/settings`).

### Alamat Lokal
- **Dashboard**: http://localhost:3000
- **API Health**: http://127.0.0.1:8000/api/health
- **Swagger API Docs**: http://127.0.0.1:8000/docs

---

## Modul Utama (Phases 1–8 Complete)
1. **Overview (`/`)**: Statistik real langsung dari SQLite + Recent Activities + System & Toolchain.
2. **Idea Research (`/research`)**: Manual input & AI-assisted research reports.
3. **Idea Library (`/ideas`)**: Search, filter, prioritas, dan seleksi ide.
4. **Creative Briefs (`/briefs`)**: Spesifikasi visual, palet warna, resolusi genap H.264, FPS, durasi, loop.
5. **Templates (`/templates`)**: Template Library (`Abstract Gradient Motion` Remotion).
6. **Production Queue (`/production`)**: Antrean job berbasis SQLite, progress bar live, cancel, retry (versi baru), log viewer.
7. **Review Center (`/review` & `/review/[versionId]`)**: Video preview besar (+ loop playback), Technical QC vs Visual QC manual, Metadata Studio editor (Adobe Stock & Pond5), Version History, dan 12 aturan approval ketat.
8. **Asset Library (`/assets`)**: Jelajah aset terversi + ekspor paket `.zip` siap upload manual (hanya versi approved).
9. **Marketplace (`/marketplace`, `/marketplace/submissions`, `/marketplace/performance`, `/marketplace/analytics`)**: Tracking submission independen Adobe Stock & Pond5, analisis kategori rejection, pencatatan performa manual per periode, dan analitik terpisah per mata uang.
10. **Settings (`/settings`)**: Diagnostik sistem live & 1-click verified SQLite backup.

---

## Dokumentasi Lengkap
- [docs/architecture.md](docs/architecture.md) — Arsitektur sistem, daftar API, dan aturan bisnis.
- [docs/database.md](docs/database.md) — Skema 17 tabel SQLite & riwayat migrasi Alembic.
- [docs/user_guide.md](docs/user_guide.md) — Panduan workflow harian dan hasil verifikasi.
- [PROGRESS.md](PROGRESS.md) — Catatan sinkronisasi lintas perangkat (Windows PC <-> MacBook Air).

---

## Legacy CLI MVP (Tetap Dipertahankan)
CLI Python v0.1.0 di `src/microstock_engine/` tetap tersedia untuk render cepat dari terminal:
- macOS: `./.venv/bin/microstock-engine preview` / `run` / `check-env`
- Windows: `.\.venv\Scripts\microstock-engine.exe preview` / `run` / `check-env`
