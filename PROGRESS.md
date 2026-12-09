# Project Progress & Cross-Device Handoff

Dokumen ini menjadi catatan sinkronisasi antara **PC Windows** dan **MacBook Air (macOS)**.
Setiap selesai task, perbarui file ini lalu `git commit` dan `git push` ke GitHub.

---

## Current Status
- **Stage:** MVP v0.1.0 selesai di-scaffold, diimplementasikan, diverifikasi lokal di PC Windows, dan sudah di-push ke GitHub.
- **Repository:** https://github.com/nicku-dev/micro_assets
- **Last updated:** 2026-12-10
- **Environment:** Python 3.11+ dengan `.venv` lokal (`numpy`, `av`).

## Completed
- [x] Salin dan selaraskan `AGENTS.md` (termasuk aturan workflow sync Git lintas perangkat) dan `SPEC.md`.
- [x] Buat struktur proyek cross-platform (`pyproject.toml`, `.gitignore`, `.gitattributes`, `config.example.toml`).
- [x] Implementasi package `src/microstock_engine/`:
  - `config.py` — loader & validator TOML + CLI override + anti-overwrite path helper.
  - `render.py` — procedural seamless-loop abstract gradient renderer (`numpy` + `av` H.264 `yuv420p` + fixed spatial dithering).
  - `metadata.py` — generator draft metadata faktual (JSON + Markdown).
  - `validate.py` — validator MP4 (PyAV / `ffprobe` fallback, label `NOT_CHECKED` bila tool tidak tersedia).
  - `cli.py` & `__main__.py` — CLI `run`, `preview`, `final`, `metadata`, `validate`, `check-env`.
- [x] Dokumentasi `README.md` lengkap (setup Windows & macOS, perintah exact, troubleshooting, checklist review manual, workflow Git PC <-> MacBook Air).
- [x] Verifikasi end-to-end lokal (`check-env` dan `run --duration 2`) di PC Windows.
- [x] Konfigurasi Antigravity IDE lintas platform: `micro_assets.code-workspace`, `.vscode/launch.json`, dan `.vscode/tasks.json` (disinkronkan ke GitHub lewat `.gitignore`).

## Next Steps (Siap Dilanjutkan di MacBook Air)
1. Clone / `git pull --ff-only` repo di MacBook Air dan buat `.venv` macOS (`python3 -m venv .venv && ./.venv/bin/python -m pip install -e .`).
2. Jalankan `./.venv/bin/microstock-engine preview` untuk meninjau visual gradien dan uji variasi `--palette` (`aurora`, `sunset`, `ocean`, `ember`, `pastel`) serta `--seed`.
3. Jalankan `./.venv/bin/microstock-engine run` (durasi default 10 detik, 1920x1080, 30 fps) lalu lakukan review manual (loop seam di QuickTime/VLC mode repeat, banding, flicker, metadata).
4. (Opsional) Kembangkan variasi gaya visual/palet tambahan atau preset 4K di `config.toml` sesuai target marketplace yang Anda pilih secara manual.
