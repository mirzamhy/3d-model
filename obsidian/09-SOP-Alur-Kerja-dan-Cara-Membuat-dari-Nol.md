---
title: SOP Alur Kerja & Cara Membuat Video 3D Prosedural dari Nol
tags:
  - sop
  - guide
  - pipeline
  - moc
created: 2026-12-22
---

# 09 — SOP Alur Kerja & Cara Membuat Video 3D Prosedural dari Nol

Dokumen ini adalah **panduan *step-by-step* lengkap (SOP)** yang bisa dipakai ulang untuk **merecreate video referensi** (seperti video contoh IG `aishift.id` → [[10-Bedah-Recreate-Video-Contoh-Skyline-R34]]) **maupun membangun dunia 3D baru dari nol** (seperti [[11-Bedah-Recreate-Video-Bandara-Juanda]]).

Kembali ke [[Home]] · Perintah CLI: [[08-Panduan-Reproduksi-dan-Perintah]] · Troubleshooting: [[07-Pelajaran-Teknis-dan-Troubleshooting]].

---

## Peta Alur Kerja 7 Tahap

```mermaid
flowchart TD
    T1["Tahap 1: Bedah Referensi & Riset Data Nyata"] --> T2["Tahap 2: Kontrak Dimensi, Pivot & Koordinat"]
    T2 --> T3["Tahap 3: Pemodelan bpy + Tekstur 4K PBR (Swarm)"]
    T3 --> T4["Tahap 4: Perakitan Dual-Scene Three.js + window.seek(t)"]
    T4 --> T5["Tahap 5: Sintesis Audio Prosedural 48 kHz Sinkron"]
    T5 --> T6["Tahap 6: Visual QA Cepat (--preview + HTML Storyboard)"]
    T6 -->|"Perlu Revisi"| T3
    T6 -->|"Perlu Revisi Framing/Lighting"| T4
    T6 -->|"ACC User"| T7["Tahap 7: Render Penuh CDP -> FFmpeg & Verifikasi MP4"]
```

---

## Tahap 1 — Bedah Referensi & Pengumpulan Data Nyata

Sebelum menulis 1 baris kode 3D, pecah target menjadi spesifikasi terukur:

1. **Untuk Recreate Video Contoh:**
   - Catat **struktur babak** (misal Pass 1 *Clay Viewport* → titik transisi → Pass 2 *Photorealistic*).
   - Hitung **durasi total, rasio aspek** (`9:16` / `16:9`), **BPM musik**, dan **detik eksak *beat drop*** (contoh Skyline: `20.0s`, 126 BPM, drop `7.60s`).
   - Petakan **daftar shot kamera** (sudut, pergerakan dolly/crane, FOV, titik *camera-locked transition* agar perpindahan dunia terasa mulus).
   - Catat **overlay UI** (kredit intro, badge, HUD, dan waktu *fade-in / fade-out*).
2. **Untuk Dunia Nyata (Bandara / Kota / Arsitektur):**
   - Ambil **citra satelit publik** via endpoint tile Web Mercator **Esri World Imagery** (`z=15` overview, `z=17` zona, `z=19` sub-meter ~0,30 m/px).
   - Ambil **vektor bangunan & jalan** via **OpenStreetMap Overpass API** lalu proyeksikan `lat/lon` ke meter lokal sejajar sumbu utama (contoh: RWY 10/28 diputar `+9.26°`).
   - Kumpulkan **foto eksterior & logo vektor SVG resmi** (Wikimedia Commons) untuk warna, proporsi, signage, dan livery tajam.

---

## Tahap 2 — Kontrak Dimensi, Pivot & Sistem Koordinat

Tetapkan aturan tunggal sebelum mulai modeling agar seluruh aset langsung "klik" tanpa melayang atau miring:

- **Satuan dunia nyata:** `1 unit = 1 meter` (`B737-800` panjang `39,47 m`, `Skyline R34` panjang `~4,60 m`).
- **Standar kontak tanah:** titik terendah ban/roda/pondasi **wajib** tepat di `Z = 0.000 m` (Blender).
- **Pivot animasi eksplisit:**
  - Mobil: pusat setiap node `Wheel_FL/FR/RL/RR` di poros as roda, sedangkan `Brake_Calipers` **dipisah** agar velg berputar sementara kaliper tetap diam.
  - Pesawat: origin `b737_garuda.glb` di **poros roda utama (MLG)** agar saat rotasi $V_r$ hidung terangkat mulus tanpa roda belakang menembus aspal; `Fan_L/R` di poros turbin; `Gear_Nose` & `Gear_Main_L/R` di engsel lipat.
  - Tower/Radar: `Aerodrome_Beacon`, `Radar_Scanner`, `SMR_Bar` dipisah di sumbu putar vertikal.
- **Aturan konversi sumbu glTF (`export_yup=True`):**
  ```text
  Blender Z-up (X, Y, Z)  --->  Three.js Y-up (X, Z, -Y)
  Hidung (+Y)             --->  Depan (-Z)
  Ekor   (-Y)             --->  Belakang (+Z)
  Atas   (+Z)             --->  Atas (+Y)
  ```

---

## Tahap 3 — Pemodelan Prosedural & Tekstur PBR di Blender 5.2 (`bpy`)

Gunakan teknik dari paper *Infinigen*, *MeshCoder*, dan *LL3M* (lihat [[02-Riset-Paper-Repo-dan-Data-GIS]]):

1. **Geometri Halus, Bukan Tumpukan Kubus:**
   - Bodi mobil/pesawat: *parametric all-quad cage*, *lofting* airfoil NACA, `SUBSURF`, `MIRROR`, dan *Boolean cutters* untuk lubang intake, lampu, atau kaca.
   - Bangunan: atap limasan/Joglo terukur, `BEVEL`, dan detail profil kolom/kisi.
2. **Tekstur HD PBR (4K/2K):**
   - Generate tekstur *Base Color* (BC), *Normal Map* panel/rivet, dan *ORM* (`R=AO`, `G=Roughness`, `B=Metallic`) menggunakan Python `Pillow + NumPy`.
   - Untuk logo/tulisan maskapai resmi: unduh **SVG asli** → rasterisasi transparan lewat Chrome headless → tempel menggunakan fungsi `paste_world_scaled()` agar proporsi tidak gepeng.
   - **Pack semua gambar** ke `.blend` sebelum ekspor `.glb` agar aset bersifat *self-contained*.
3. **Skalakan dengan Swarm Sub-Agent Paralel:**
   - Untuk proyek besar (seperti Juanda 10 `.glb`), bagi ke beberapa sub-agent independen (Terminal, ATC/Radar, Pesawat Hero, Scene/Audio) dengan **kontrak nama node & nama material yang dikunci di awal**.
4. **Gerbang QA Blender:**
   - Setiap skrip wajib me-render `4–5` sudut studio (`BLENDER_EEVEE`), mencetak *triangle count*, *bbox*, dan memeriksa `min_z == 0.0000` sebelum ekspor.
   - Jalankan pass diagnostik multi-layer lewat `tools/inspect_glb.py -- <file.glb> <out_dir> --all-passes` untuk menghasilkan **`--zebra`**, **`--clay`**, dan **`--wireframe`** sebelum lanjut ke tahap livery atau Three.js.

> [!IMPORTANT] Upgrade Pipeline v2 (Dari Bedah 5 Video)
> - **Mobil / Hard-Surface Hero:** Jangan pakai *monolithic loft 45k + Boolean cutters* (penyebab permukaan lembek & tanpa *shut line* pada bodi melengkung). Wajib ikuti **alur 8 tahap Class-A** (`Measure → Feature Curves → Sparse Quad Cage → SubD + Zebra QA → Cut Panels → Hollow Vents + Internals → Assemble → Calibrated PBR`) di [[18-Playbook-Prompt-dan-Pipeline-v2]].
> - **Lingkungan Sinematik & Kota Nyata:** Pakai brief prompt 4 lapis (FG/MG/BG/Atmosfer) dan arsitektur **Dual-Mode OSM + NASA DEM + ESRI + Three.js** dari [[17-Bedah-5-Video-Referensi-3D-AI]].

---

## Tahap 4 — Perakitan Dual-Scene Three.js WebGL2

1. **Bangun Dua Scene Paralel (`clayScene` & `realScene`):**
   - `clayScene`: kloning seluruh `.glb` dengan palet *pastel clay* (+ opsional `EdgesGeometry` *wireframe* tipis).
   - `realScene`: PBR asli + `PMREMGenerator` environment + `PCFSoftShadowMap` `2048×2048` + kabut atmosfer.
2. **Wajib Jalankan Optimasi Tekstur GLB:**
   - Set **`anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy())`** pada semua tekstur GLB.
   - Saat mengganti tekstur `.map` pada kloning GLB (seperti Lion Air/Citilink), wajib **`o.material = o.material.clone()`** dan **`tex.flipY = false`**.
3. **Komposit Linear HDR:**
   - Render `clayScene` → `clayTarget` (`HalfFloatType`, `NoToneMapping`).
   - Render `realScene` → `subTarget` → akumulasi `accumTarget` (*sub-sample motion blur*) → `UnrealBloomPass` (threshold tinggi **`2.75–3.0`** agar cat putih tidak silau).
   - Gabungkan keduanya di `finalMat` (cut *beat drop* atau GLSL *scan-line wipe* cyan + **ACES Filmic tone mapping** + *vignette* + `linearToSRGB`).
4. **Arsitektur Deterministik `window.seek(t)`:**
   - Semua posisi mobil, putaran roda, awan, radar, bendera, kamera, overlay HTML, dan HUD **wajib dihitung langsung dari parameter `t`** (tanpa `requestAnimationFrame` / `Clock` / `getDelta()`).

---

## Tahap 5 — Sintesis Audio Prosedural Sinkron (`48 kHz` Stereo)

- Tulis skrip Python (`numpy` + `scipy`) dengan `DURATION` **persis sama** dengan durasi `scene.js` (mencegah FFmpeg `-shortest` memotong video!).
- Kunci tempo di grid BPM (`BEAT = 60 / BPM`):
  - Pass 1: *pulse* minimal + *riser* menuju titik transisi.
  - Titik transisi: *breath gap* singkat (`0.18–0.20s`) + *impact* / *wipe whoosh* tepat di *beat drop*.
  - Pass 2: musik utama + SFX realistis (hujan/mesin RB26 atau *idle hum* → VHF `TWR 118.3` → *spool-up* CFM56 → *Doppler climb*).
- Akhiri dengan *cosine fade-out* + normalisasi peak **`-1.00 dBFS`** (`0` *clipping*).

---

## Tahap 6 — Visual QA Cepat (`--preview` & HTML Draft Storyboard)

Jangan pernah langsung render 600–960 frame (~15–21 menit)!

1. Jalankan `node render_video.mjs --preview` untuk menangkap `12–16` PNG keyframe krusial dalam **`~28 detik`**.
2. Jahit menjadi *contact sheet* PNG + **HTML Draft Storyboard** (versi lightbox interaktif & versi inline `< 512 KB`).
3. Periksa semua masalah visual: *framing 9:16*, objek melayang, teks terbalik, *bloom* silau, area kosong, dan kontras HUD.
4. Revisi → re-run `--preview` sampai **semua 16 frame bersih & disetujui**.

---

## Tahap 7 — Render Penuh CDP → FFmpeg & Verifikasi Final

1. Node.js meluncurkan Chrome headless (`--use-gl=angle --use-angle=d3d11`), mengunci viewport (`720×1280`), dan memanggil `window.seek(f / 30)` untuk setiap frame.
2. Screenshot JPEG (`quality: 95`) di-*pipe* langsung ke `stdin` FFmpeg:
   - Video: `libx264`, `-preset medium`, `-crf 17`, lalu konversi ke `yuv420p` *limited range* BT.709
   - Audio: `aac`, `-b:a 192k`, `-shortest`, `-movflags +faststart`.
3. **Verifikasi wajib setelah selesai:**
   - Cek `ffprobe`: durasi eksak, jumlah frame (`fps × durasi`), resolusi, `48000 Hz` stereo.
   - Ekstrak `4–6` frame **langsung dari MP4 hasil encode** lalu inspeksi visual (memastikan kompresi H.264 & muxing bebas artefak).

---

## Checklist Cepat Proyek Baru

- [ ] Referensi visual / GIS / SVG logo resmi sudah terkumpul.
- [ ] Kontrak nama node, pivot, `Z = 0.000 m`, & konversi `(X, Z, -Y)` tertulis.
- [ ] Skrip `bpy` lulus cek bbox, `tris`, dan render studio multi-sudut.
- [ ] `window.seek(t)` deterministik, `anisotropy = 16`, `flipY = false`, threshold bloom `>= 2.75`.
- [ ] `audio.wav` durasi **identik** dengan `DURATION` di `scene.js` & `render_video.mjs`.
- [ ] Preview PNG (`--preview`) & HTML draft storyboard sudah lulus inspeksi visual.
- [ ] MP4 final lulus `ffprobe` (`yuv420p`, `tv`, `bt709`) + cek visual frame hasil encode.

Lanjut bedah studi kasus nyata:
- [[10-Bedah-Recreate-Video-Contoh-Skyline-R34]]
- [[11-Bedah-Recreate-Video-Bandara-Juanda]]
- [[17-Bedah-5-Video-Referensi-3D-AI]]
- [[18-Playbook-Prompt-dan-Pipeline-v2]]
- [[19-Alur-Produksi-CGI-VFX-Blender-ThreeJS]]
- [[21-Breakdown-Clay-MatCap-dan-Pass-CGI]]
