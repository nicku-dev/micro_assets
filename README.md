# Microstock Engine (MVP)

Pipeline Python lokal, deterministik, dan ramah pemula untuk membuat **video animasi *abstract gradient* original** yang dirancang agar **seamless loop**, lengkap dengan preview cepat, MP4 final, draft metadata, dan laporan validasi.

> **Penting:** Tool ini bekerja 100% lokal. Review visual, kelayakan komersial, aturan masing-masing marketplace, dan upload ke marketplace tetap dilakukan **secara manual oleh Anda**. Validasi teknis bukan jaminan lolos kurasi marketplace dan bukan nasihat hukum.

---

## Fitur MVP
- **Visual prosedural original**: gradien lembut multi-lobe berpola organik tanpa aset pihak ketiga (tanpa gambar, font, logo, musik, atau template eksternal).
- **Seamless loop deterministik**: fase animasi menggunakan harmonik periodik `theta = 2 * pi * k / N` (`k = 0..N-1`) dengan `seed` tetap sehingga hasil bisa diulang persis sama di Windows maupun macOS.
- **Konfigurasi fleksibel**: ubah resolusi (`width`, `height`), `fps`, `duration`, `seed`, `palette`, dan kualitas (`crf`) lewat `config.toml` atau argumen CLI tanpa menyentuh kode renderer.
- **Anti-overwrite otomatis**: file output lama tidak pernah ditimpa diam-diam; nama baru otomatis diberi akhiran `_002`, `_003`, dst.
- **Metadata draft & laporan validasi**: menghasilkan file `.json` + `.md` faktual serta laporan validasi (cek yang tidak tersedia dilaporkan jelas sebagai `NOT_CHECKED`).

---

## Prasyarat & Setup

### Yang dibutuhkan
- **Python 3.11+** (sudah membawa `tomllib` di standard library).
- **2 package Python** di dalam virtual environment proyek `.venv` (terisolasi, tidak mengubah sistem OS):
  - `numpy` — kalkulasi piksel gradien cepat & deterministik.
  - `av` (PyAV) — menyertakan library FFmpeg bawaan untuk encode MP4 (H.264 `libx264`, `yuv420p`) sekaligus probe/validasi MP4 tanpa perlu instal `ffmpeg`/`ffprobe` secara global.

### Setup di Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
```

### Setup di macOS (MacBook Air — Terminal / zsh)
```bash
python3 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -e .
```

> Catatan: Anda juga bisa memanggil perintah langsung tanpa mengaktifkan shell environment memakai `.\.venv\Scripts\microstock-engine.exe` (Windows) atau `./.venv/bin/microstock-engine` (macOS).

---

## Buka & Jalankan di Antigravity IDE (Windows & macOS)
1. Buka file workspace **`micro_assets.code-workspace`** lewat menu **File → Open Workspace from File...** di Antigravity IDE.
2. Pilih cara menjalankan yang paling nyaman:
   - **Run & Debug (`F5` / tab Run and Debug)** lewat `.vscode/launch.json` — tersedia preset *Quick Preview*, *Full Run*, *Full Run (Fast 2s Test)*, *Final MP4*, *Metadata Draft Only*, dan *Check Environment* (otomatis memakai `.venv` Windows maupun macOS; membutuhkan ekstensi Python Debugger/`debugpy`).
   - **Terminal → Run Task (`Ctrl+Shift+B` di Windows / `Cmd+Shift+B` di macOS)** lewat `.vscode/tasks.json` — langsung menjalankan CLI `.venv` tanpa perlu ekstensi debugger tambahan (default build task: *Quick Preview*).

---

## Perintah Utama (Copy-Paste Ready)

Salin contoh konfigurasi jika ingin mengubah pengaturan permanen:
- Windows: `Copy-Item config.example.toml config.toml`
- macOS: `cp config.example.toml config.toml`

Jika `config.toml` belum dibuat, program otomatis memakai `config.example.toml`.

### 1. Cek environment (read-only)
- **Windows:** `.\.venv\Scripts\microstock-engine.exe check-env`
- **macOS:** `./.venv/bin/microstock-engine check-env`

### 2. Jalankan pipeline lengkap (Preview + Final MP4 + Metadata + Validasi)
- **Windows:** `.\.venv\Scripts\microstock-engine.exe run`
- **macOS:** `./.venv/bin/microstock-engine run`

### 3. Render preview cepat saja (640x360, 15 fps)
- **Windows:** `.\.venv\Scripts\microstock-engine.exe preview`
- **macOS:** `./.venv/bin/microstock-engine preview`

### 4. Render final MP4 + Metadata + Validasi
- **Windows:** `.\.venv\Scripts\microstock-engine.exe final`
- **macOS:** `./.venv/bin/microstock-engine final`

### 5. Buat draft metadata saja (dari konfigurasi)
- **Windows:** `.\.venv\Scripts\microstock-engine.exe metadata`
- **macOS:** `./.venv/bin/microstock-engine metadata`

### 6. Validasi file MP4 yang sudah ada
- **Windows:** `.\.venv\Scripts\microstock-engine.exe validate output/final/<nama_file>.mp4 --profile final`
- **macOS:** `./.venv/bin/microstock-engine validate output/final/<nama_file>.mp4 --profile final`

### Contoh Override Parameter lewat CLI (tanpa edit kode)
```powershell
# Ubah resolusi ke 4K, 30 fps, durasi 8 detik, palet sunset, seed 108
.\.venv\Scripts\microstock-engine.exe run --width 3840 --height 2160 --fps 30 --duration 8 --palette sunset --seed 108
```
Palet bawaan: `aurora`, `sunset`, `ocean`, `ember`, `pastel`, atau `custom` (diatur di `config.toml`).

---

## Lokasi Output & Cara Menghindari Overwrite

Semua hasil disimpan di folder `output/` (diabaikan oleh `.gitignore` agar tidak memenuhi GitHub):
- `output/previews/` — video preview MP4 beresolusi rendah
- `output/final/` — video MP4 final
- `output/metadata/` — draft metadata (`*_metadata.json`, `*_metadata.md`) dan laporan validasi (`*_validation.json`)

**Anti-overwrite:** Jika file dengan nama yang sama sudah ada, program otomatis menyimpan ke nama unik (`_002`, `_003`, dst.) sehingga render lama tetap aman.

**Membersihkan file output proyek:** Cukup hapus isi folder `output/` secara manual bila sudah tidak diperlukan. Jangan hapus file kode sumber.

---

## Metode Loop & Keterbatasannya
- Setiap pergerakan warna dan *domain warp* dihitung menggunakan fungsi periodik `sin`/`cos` dengan sudut `theta = 2 * pi * k / N` (`k = 0..N-1`) dan frekuensi bilangan bulat (`1` atau `2` siklus per durasi). Dengan begitu, transisi dari frame terakhir (`N-1`) kembali ke frame pertama (`0`) memiliki langkah gerak yang sama persis dengan antar-frame normal (tanpa jeda dan tanpa frame ganda).
- Program menambahkan *fixed deterministic spatial dithering* ringan untuk mengurangi *8-bit color banding* tanpa menimbulkan *shimmer*/*flicker*.
- **Keterbatasan:** Kompresi lossy H.264 tetap bisa menghasilkan perbedaan piksel kecil antara frame akhir dan awal. Selalu cek hasil akhirnya dengan pemutaran **Repeat / Loop** di video player.

---

## Workflow Lintas Perangkat (PC Windows <-> MacBook Air via GitHub)

Agar pekerjaan dari PC Windows bisa langsung dilanjutkan di MacBook Air kantor (dan sebaliknya):

### Sebelum mulai kerja di perangkat mana pun (Pull dulu)
```bash
git status
git pull --ff-only
```
Lalu baca [PROGRESS.md](PROGRESS.md) untuk melihat status terakhir dan langkah berikutnya.

### Setelah selesai setiap task (Simpan & Push ke GitHub)
1. Perbarui `PROGRESS.md` (ringkasan apa yang selesai & langkah berikutnya).
2. Pastikan hanya kode/dokumen yang ikut commit (`output/` dan `.venv/` otomatis diabaikan `.gitignore`).
3. Commit dan push:
```bash
git status
git add .
git commit -m "Jelaskan perubahan task secara singkat"
git push
```

### Pertama kali buka di MacBook Air
```bash
git clone https://github.com/nicku-dev/micro_assets.git
cd micro_assets
python3 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -e .
./.venv/bin/microstock-engine check-env
```

---

## Error Umum & Solusinya

| Pesan Error / Masalah | Penyebab | Solusi |
|---|---|---|
| `width and height must be even numbers` | H.264 (`yuv420p`) mewajibkan lebar & tinggi bilangan genap | Gunakan angka genap (mis. `1920x1080`, `1280x720`, `3840x2160`) |
| `Missing required Python packages: numpy, av` | Menjalankan Python global, bukan Python dari `.venv` | Gunakan `.\.venv\Scripts\microstock-engine.exe` (Windows) atau `./.venv/bin/microstock-engine` (macOS) |
| `[NOT_CHECKED]` pada laporan validasi | Tool probe (`av` atau `ffprobe`) tidak tersedia di Python yang dipakai | Jalankan via `.venv` proyek yang sudah terpasang `av` & `numpy` |
| `Could not parse config file` | Salah sintaks TOML di `config.toml` (mis. tanda kutip kurang) | Bandingkan dengan `config.example.toml` dan perbaiki baris yang disebut |
| PowerShell menolak `Activate.ps1` | ExecutionPolicy Windows membatasi skrip | Tidak perlu mengubah setting Windows — cukup jalankan langsung `.\.venv\Scripts\microstock-engine.exe ...` |

---

## Checklist Review Manual (Wajib Sebelum Upload ke Marketplace)

- [ ] **Loop seam:** Putar video dengan mode *Repeat/Loop* dan pastikan transisi akhir ke awal mulus tanpa lonjakan atau jeda.
- [ ] **Banding & artefak:** Periksa area gradien gelap/tengah pada zoom 100% untuk memastikan tidak ada *color banding* berat atau *macroblocking*.
- [ ] **Kualitas kompresi:** Pastikan gerak tetap bersih tanpa *smearing* (jika perlu, turunkan nilai `crf`, misal dari `18` ke `16`).
- [ ] **Flicker:** Tonton penuh dari awal sampai akhir untuk memastikan tidak ada kedipan (*flashing*/*strobing*).
- [ ] **Orisinalitas & IP:** Pastikan tidak ada aset pihak ketiga, logo, teks tidak sengaja, atau bentuk mirip merek dagang.
- [ ] **Akurasi metadata:** Edit draft judul, deskripsi, dan keyword di `output/metadata/*_metadata.md` agar 100% akurat.
- [ ] **Aturan marketplace:** Cek syarat teknis terbaru tiap platform (resolusi, FPS, durasi minimal/maksimal, codec, dan kebijakan konten prosedural/generatif) secara manual.
