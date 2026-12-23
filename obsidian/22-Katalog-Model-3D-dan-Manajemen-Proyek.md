---
title: Katalog Model 3D dan Manajemen Proyek
tags:
  - katalog
  - model-3d
  - proyek
  - storage
  - moc
created: 2026-12-24
updated: 2026-12-24
---

<!-- c2f:catalog:start -->
# 22 — Katalog Model 3D & Manajemen Proyek (`clay2final`)

[[Home|Home]] · [[16-Papan-Referensi|Papan Referensi]] · [[15-Galeri-Gaya-3D|Galeri Gaya 3D]] · [[18-Playbook-Prompt-dan-Pipeline-v2|Playbook v2]] · [[21-Breakdown-Clay-MatCap-dan-Pass-CGI|Breakdown Clay & Pass]]

> [!INFO] Sinkronisasi Otomatis
> Catatan ini dibuat otomatis oleh `node cli/clay2final.mjs catalog`. Setiap kali kamu menambah model `.glb` baru atau membuat proyek video lewat `clay2final init`, jalankan ulang perintah tersebut. Catatan manual di bawah penanda `c2f:catalog:end` akan tetap dipertahankan.

**Ringkasan Cepat:** `24` file `.glb` terindeks (total **111.64 MB**, `2` sample *CC0* siap deploy) · **329.47 MB** *Tier 2* (aman hapus) · **567.65 MB** *Tier 2b* (render mahal) · **50.10 MB** *Tier 3* (draft/WAV terverifikasi) · **39.38 MB** *Perlu Tinjauan Manual*.

---

## 1. Katalog Model 3D Tersedia (Siap Jadi Referensi & Pakai Ulang)

Gunakan kolom **Pakai Ulang** langsung saat membuat proyek video baru agar model lama langsung terhubung sebagai referensi/aset utama:

```powershell
node cli/clay2final.mjs init nama-video-baru --model skyline_r34
```

| ID Model | Kategori, Varian, Source & Lisensi | File `.glb` (Ukuran) | Geometri (Mesh · Tris · Mat · Dimensi W×L×H) | Skrip Builder | Catatan Obsidian | Pakai Ulang |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `skyline_r34` | Mobil / Otomotif (Master PBR)<br/>`repo` · Belum diverifikasi | [models/skyline_r34/skyline_r34.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/skyline_r34.glb) (4.09 MB) | 17 mesh · 127,348 tris · 31 mat<br/>1.93×4.59×1.34 m | [build_r34.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/build_r34.py) | [[Ref-Skyline-R34]], [[03-Proyek-Skyline-R34-dan-WALLE]] | `--model skyline_r34` |
| `skyline_r34_clay` | Mobil / Otomotif (Clay)<br/>`repo` · Belum diverifikasi | [models/skyline_r34/skyline_r34_clay.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/skyline_r34_clay.glb) (3.32 MB) | 17 mesh · 127,348 tris · 31 mat<br/>1.93×4.59×1.34 m | [build_r34.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/build_r34.py) | [[Ref-Skyline-R34]], [[03-Proyek-Skyline-R34-dan-WALLE]] | `--model skyline_r34_clay` |
| `car` | F1 / Motorsport (Master PBR)<br/>`local-only` · Belum diverifikasi | [final-lap/car/car.glb](file:///C:/Mirza%20Personal/3d-studio-lab/final-lap/car/car.glb) (3.73 MB) | 27 mesh · 131,458 tris · 19 mat<br/>2×5.65×1.1 m | [build_car.py](file:///C:/Mirza%20Personal/3d-studio-lab/final-lap/car/build_car.py) | [[Ref-F1-Abu-Dhabi-2021]], [[13-Proyek-The-Final-Lap]] | `--model car` |
| `cendol44` | F1 / Motorsport (Master PBR)<br/>`local-only` · Belum diverifikasi | [final-lap/car44/cendol44.glb](file:///C:/Mirza%20Personal/3d-studio-lab/final-lap/car44/cendol44.glb) (9.01 MB) | 30 mesh · 169,924 tris · 26 mat<br/>2×5.66×1.1 m | [build_car44.py](file:///C:/Mirza%20Personal/3d-studio-lab/final-lap/car44/build_car44.py) | [[Ref-F1-Abu-Dhabi-2021]], [[13-Proyek-The-Final-Lap]] | `--model cendol44` |
| `rb20` | F1 / Motorsport (Master PBR)<br/>`local-only` · Belum diverifikasi | [models/rb20/rb20.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/rb20/rb20.glb) (7.95 MB) | 23 mesh · 258,062 tris · 14 mat<br/>2×5.66×1.1 m | [build_rb20.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/rb20/build_rb20.py) | [[12-Proyek-F1-Red-Bull-RB20]] | `--model rb20` |
| `rb33_verstappen` | F1 / Motorsport (Master PBR)<br/>`local-only` · Belum diverifikasi | [models/rb33_verstappen/rb33_verstappen.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/rb33_verstappen/rb33_verstappen.glb) (11.80 MB) | 24 mesh · 271,870 tris · 24 mat<br/>2×5.66×1.1 m | [build_rb33.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/rb33_verstappen/build_rb33.py) | [[Ref-F1-Abu-Dhabi-2021]], [[13-Proyek-The-Final-Lap]] | `--model rb33_verstappen` |
| `w11_hamilton` | F1 / Motorsport (Master PBR)<br/>`local-only` · Belum diverifikasi | [models/w11_hamilton/w11_hamilton.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/w11_hamilton/w11_hamilton.glb) (11.95 MB) | 28 mesh · 225,140 tris · 29 mat<br/>2.04×5.69×1.1 m | [build_w11.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/w11_hamilton/build_w11.py) | [[Ref-F1-Abu-Dhabi-2021]], [[13-Proyek-The-Final-Lap]] | `--model w11_hamilton` |
| `w11_hamilton_clay` | F1 / Motorsport (Clay)<br/>`local-only` · Belum diverifikasi | [models/w11_hamilton/w11_hamilton_clay.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/w11_hamilton/w11_hamilton_clay.glb) (4.56 MB) | 27 mesh · 157,712 tris · 28 mat<br/>2.04×5.69×1.1 m | [build_w11.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/w11_hamilton/build_w11.py) | [[Ref-F1-Abu-Dhabi-2021]], [[13-Proyek-The-Final-Lap]] | `--model w11_hamilton_clay` |
| `airport_life` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/airport_life.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/airport_life.glb) (0.97 MB) | 26 mesh · 20,338 tris · 45 mat<br/>18.65×11.34×9.48 m | [build_airport_life.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_airport_life.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model airport_life` |
| `atc_tower_juanda` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/atc_tower_juanda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/atc_tower_juanda.glb) (4.07 MB) | 8 mesh · 11,934 tris · 26 mat<br/>59.01×27.7×70.58 m | [build_atc_tower.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_atc_tower.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model atc_tower_juanda` |
| `b737_garuda` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/b737_garuda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/b737_garuda.glb) (6.63 MB) | 16 mesh · 81,978 tris · 20 mat<br/>35.78×39.47×12.55 m | [build_b737_garuda.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_b737_garuda.py) | [[Ref-B737-800-Garuda]], [[05-Garuda-B737-4K-Livery-dan-Geometri]] | `--model b737_garuda` |
| `gedung_radar` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/gedung_radar.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/gedung_radar.glb) (2.22 MB) | 4 mesh · 11,292 tris · 14 mat<br/>48.55×36×31.94 m | [build_atc_tower.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_atc_tower.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model gedung_radar` |
| `gse_props` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/gse_props.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/gse_props.glb) (0.36 MB) | 5 mesh · 4,420 tris · 16 mat<br/>47.87×9.6×30.8 m | [build_juanda_terminals.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_juanda_terminals.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model gse_props` |
| `juanda_landmarks` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/juanda_landmarks.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/juanda_landmarks.glb) (9.38 MB) | 5 mesh · 5,972 tris · 18 mat<br/>478.4×66.7×28 m | [build_juanda_terminals.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_juanda_terminals.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model juanda_landmarks` |
| `south_smr_tower` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/south_smr_tower.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/south_smr_tower.glb) (0.64 MB) | 3 mesh · 2,690 tris · 9 mat<br/>10.6×10.6×30.38 m | [build_atc_tower.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_atc_tower.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model south_smr_tower` |
| `terminal1_juanda` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/terminal1_juanda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/terminal1_juanda.glb) (6.36 MB) | 7 mesh · 20,828 tris · 18 mat<br/>321.2×91.63×39.5 m | [build_juanda_terminals.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_juanda_terminals.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model terminal1_juanda` |
| `terminal2_juanda` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/terminal2_juanda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/terminal2_juanda.glb) (5.52 MB) | 4 mesh · 20,510 tris · 13 mat<br/>238.23×98.14×23.45 m | [build_juanda_terminals.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_juanda_terminals.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model terminal2_juanda` |
| `vehicles` | Pesawat & Bandara (Master PBR)<br/>`repo` · Belum diverifikasi | [juanda-airport/models/vehicles.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/vehicles.glb) (3.12 MB) | 21 mesh · 80,776 tris · 29 mat<br/>6.6×12.14×4.96 m | [build_vehicles.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_vehicles.py) | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model vehicles` |
| `walle` | Karakter / Robot (Master PBR)<br/>`repo` · Belum diverifikasi | [models/walle/walle.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/walle.glb) (8.34 MB) | 518 mesh · 82,920 tris · 16 mat<br/>1.38×1.4×1.52 m | [build_walle.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/build_walle.py) | [[Ref-WALL-E]], [[03-Proyek-Skyline-R34-dan-WALLE]] | `--model walle` |
| `RobotExpressive` | Sample CC0 (Master PBR)<br/>`cc0` · CC0 (Siap Deploy) | [references/RobotExpressive.glb](file:///C:/Mirza%20Personal/3d-studio-lab/references/RobotExpressive.glb) (0.44 MB) | 15 mesh · 3,314 tris · 3 mat<br/>3.1×2.79×5.03 m | — | — | `--model RobotExpressive` |
| `ToyCar` | Sample CC0 (Master PBR)<br/>`cc0` · CC0 (Siap Deploy) | [references/ToyCar.glb](file:///C:/Mirza%20Personal/3d-studio-lab/references/ToyCar.glb) (5.17 MB) | 3 mesh · 108,936 tris · 3 mat<br/>0.07×0.07×0.03 m | — | — | `--model ToyCar` |
| `A320_nologo` | Referensi Lokal (Master PBR)<br/>`repo` · Referensi Lokal (Non-Deploy) | [juanda-airport/references/aircraft/A320_nologo.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/aircraft/A320_nologo.glb) (0.24 MB) | 1 mesh · 5,229 tris · 1 mat<br/>37.68×35.48×11.32 m | — | [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model A320_nologo` |
| `B737_nologo` | Referensi Lokal (Master PBR)<br/>`repo` · Referensi Lokal (Non-Deploy) | [juanda-airport/references/aircraft/B737_nologo.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/aircraft/B737_nologo.glb) (0.17 MB) | 1 mesh · 2,670 tris · 1 mat<br/>37.87×35.74×11.88 m | — | [[Ref-B737-800-Garuda]], [[04-Proyek-Bandara-Juanda-3D-Assets]] | `--model B737_nologo` |
| `ferrari` | Referensi Lokal (Master PBR)<br/>`repo` · Referensi Lokal (Non-Deploy) | [references/ferrari.glb](file:///C:/Mirza%20Personal/3d-studio-lab/references/ferrari.glb) (1.60 MB) | 51 mesh · 358,788 tris · 17 mat<br/>2.26×4.53×1.24 m | — | [[21-Breakdown-Clay-MatCap-dan-Pass-CGI]] | `--model ferrari` |

---

## 2. Galeri Referensi Visual Model Sebelumnya

Pratinjau cepat aset yang sudah memiliki lampiran terverifikasi di dalam vault `obsidian/attachments/`:

| Model A | Model B |
| :--- | :--- |
| **`skyline_r34`** (4.09 MB)<br/>![[attachments/gaya/realistis_skyline.jpg\|280]] | **`skyline_r34_clay`** (3.32 MB)<br/>![[attachments/gaya/clay-pastel_skyline.jpg\|280]] |
| **`rb20`** (7.95 MB)<br/>![[attachments/rb20_photo_match.png\|280]] | **`atc_tower_juanda`** (4.07 MB)<br/>![[attachments/atc_full.png\|280]] |
| **`b737_garuda`** (6.63 MB)<br/>![[attachments/b737_front.png\|280]] | **`terminal1_juanda`** (6.36 MB)<br/>![[attachments/t1_airside.png\|280]] |
| **`terminal2_juanda`** (5.52 MB)<br/>![[attachments/t2_3q.png\|280]] | **`walle`** (8.34 MB)<br/>![[attachments/gaya/realistis_walle.jpg\|280]] |
| **`ferrari`** (1.60 MB)<br/>![[attachments/cgi-breakdown/blender_5pass_breakdown_ferrari.jpg\|280]] |   |

> [!TIP] Tambah Referensi Baru
> Lihat [[16-Papan-Referensi]] untuk menempel foto acuan (*front, side, 3/4, detail*) sebelum membuat model hero baru dari nol.

---

## 3. Standar Pemfolderan Proyek Video (`projects/<slug>/`)

Setiap kali ingin membuat video baru, satu perintah CLI langsung membuat struktur rapi dan catatan proyek di `obsidian/notes/`:

```powershell
# Pakai template default (sample CC0)
node cli/clay2final.mjs init kejar-kejaran-malam --template car-reel

# Pakai ulang model 3D lama dari katalog
node cli/clay2final.mjs init review-r34 --model skyline_r34
```

```text
projects/<slug>/
├── project.json          # Kontrak tunggal: kamera, shot, mode previs/clay/final, durasi
├── README.md             # Cheatsheet perintah studio / render / verify / clean (relatif repo)
├── reference/            # Foto acuan, blueprint, moodboard, reference.md (TERLINDUNGI)
├── model/                # Skrip Blender (build_proxy.py, build_hero.py), *.glb (TERLINDUNGI)
├── video/
│   ├── audio/            # make_audio.py & audio.wav (WAV hanya terhapus bila disebut skrip)
│   ├── previs.mp4        # Draft blocking (Tier 3 bila ada final*.mp4 lebih baru)
│   └── final.mp4         # Master video final terverifikasi (TERLINDUNGI)
└── frame/                # Hasil --preview & cache frame (sheet/perbandingan tetap disimpan)
    └── README.md         # Penanda folder cache aman-hapus (opsional tambah .c2fkeep untuk kunci)
```

---

## 4. Kebijakan Penyimpanan Efektif (3-Tier Retention + Tier 2b) & Audit Disk Live

Kenapa `clay2final render` sudah hemat ruang? Karena setiap frame dari Headless Chrome langsung dikirim (*pipe*) ke FFmpeg via `image2pipe` tanpa menumpuk ratusan PNG di disk (**0 MB** *frame dump* untuk render MP4 penuh!).

| Tier | Isi | Aturan Penyimpanan |
| :--- | :--- | :--- |
| **Tier 1 — WAJIB SIMPAN (Sumber Kebenaran)** | `project.json`, `*.py`, `*.js`, `*.mjs`, `reference/`, `model/` (termasuk `model/parts/*.glb`), `video/final*.mp4`, `obsidian/`, folder ber-`.c2fkeep`, serta contact sheet (`perbandingan_*`, `*_sheet.*`) | **Jangan dihapus.** |
| **Tier 2 — AMAN DIHAPUS OTOMATIS** | Isi `frame/` (kecuali `README.md`/sheet), `preview_frames*/`, `verify_frames*/`, `parts/` (hanya bila isinya `.mp4/.txt/.log`), `*.blend1`, `__pycache__/` | Bersihkan rutin lewat `clay2final clean <dir> --apply`. |
| **Tier 2b — RENDER MAHAL (`--include-renders`)** | `frames/` (mis. input JPG komposit Blender `dan-cooper/blender/frames`), `render_frames*/` | **Tidak ikut terhapus** pada `clean --apply` biasa; wajib flag `--include-renders`. |
| **Tier 3 — HAPUS OPSIONAL (`--include-drafts`)** | Draft MP4 non-`final` yang **sudah ada master lebih baru** di folder sama, serta `.wav` yang namanya **eksplisit disebut** di skrip `make_audio.py` lokal | Hapus dengan `--include-drafts` setelah `final.mp4` lolos `verify`. |
| **Perlu Tinjauan Manual** | WAV non-VO yang tidak disebut di skrip generator, `final*_v*.mp4`, atau draft tanpa master lebih baru | **Tidak pernah dihapus otomatis.** |

### Audit Disk Workspace Saat Ini (`2026-12-24`)

| Folder | Total Ukuran | Tier 2 (Aman) | Tier 2b (Render Mahal) | Tier 3 (Draft/WAV Valid) | Perlu Tinjauan |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `dan-cooper/` | 883.14 MB | 17.30 MB | 567.65 MB | 26.02 MB | 0 B |
| `final-lap/` | 792.63 MB | 277.07 MB | 0 B | 14.56 MB | 39.38 MB |
| `juanda-airport/` | 165.05 MB | 28.31 MB | 0 B | 5.86 MB | 0 B |
| `models/` | 125.45 MB | 79.2 KB | 0 B | 0 B | 0 B |
| `video-skyline/` | 30.01 MB | 6.71 MB | 0 B | 3.66 MB | 0 B |
| `obsidian/` | 18.45 MB | 0 B | 0 B | 0 B | 0 B |
| `references/` | 15.49 MB | 0 B | 0 B | 0 B | 0 B |
| `vendor/` | 14.76 MB | 0 B | 0 B | 0 B | 0 B |
| **TOTAL TERPANTAU** | **1.93 GB** | **329.47 MB** | **567.65 MB** | **50.10 MB** | **39.38 MB** |

> [!WARNING] Dry-Run Default & Pengaman `--all`
> Perintah `node cli/clay2final.mjs clean` **tidak pernah menghapus file** tanpa flag `--apply`, dan menghapus dari root repo wajib menambah `--all`:
> ```powershell
> node cli/clay2final.mjs clean projects/review-r34             # cek dulu (dry-run)
> node cli/clay2final.mjs clean projects/review-r34 --apply     # hapus Tier 2 saja
> node cli/clay2final.mjs clean projects/review-r34 --apply --include-drafts
> node cli/clay2final.mjs clean --all --apply                   # root repo: Tier 2 saja
> ```

---

## 5. Daftar Proyek Video (`projects/` & Arsip Lab)

| Folder | Proyek | Struktur | Ukuran | Model Referensi | Status | Catatan Obsidian |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| `video-skyline/` | Nissan Skyline GT-R R34 Reel *(Arsip Lab)* | Struktur lama | 30.01 MB | — | Final MP4 ada | [[10-Bedah-Recreate-Video-Contoh-Skyline-R34]] |
| `juanda-airport/` | Bandara Internasional Juanda v3 *(Arsip Lab)* | Struktur lama | 165.05 MB | — | Final MP4 ada | [[11-Bedah-Recreate-Video-Bandara-Juanda]] |
| `final-lap/` | The Final Lap (Abu Dhabi 2021) *(Arsip Lab)* | Struktur lama | 792.63 MB | — | Final MP4 ada | [[13-Proyek-The-Final-Lap]] |
| `dan-cooper/` | Film Dokumenter Dan Cooper (65s) *(Arsip Lab)* | Struktur lama | 883.14 MB | — | Final MP4 ada | [[20-Film-Dan-Cooper]] |
<!-- c2f:catalog:end -->
