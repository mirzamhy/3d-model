---
title: Arsitektur Pipeline 3D-to-Video 100% Lokal
tags:
  - pipeline
  - blender
  - threejs
  - ffmpeg
  - audio
created: 2026-12-22
---

# 01 — Arsitektur Pipeline 3D-to-Video (100% Lokal)

Seluruh video (Skyline R34 & Bandara Juanda v3) dibuat **tanpa cloud rendering & tanpa software berbayar** dengan menggabungkan **Blender 5.2 headless (`bpy`)**, **Python (Pillow + NumPy + SciPy)**, **Three.js WebGL2**, **Headless Chrome CDP**, dan **FFmpeg**.

Kembali ke [[Home]] · Lihat troubleshooting di [[07-Pelajaran-Teknis-dan-Troubleshooting]].

---

## Diagram Aliran Data Lengkap

```mermaid
flowchart TD
    subgraph S1["1. Riset & Referensi"]
        R1["OSM Overpass API (JSON GIS)"]
        R2["Esri World Imagery Tiles (z=15/17/19)"]
        R3["Wikimedia Commons SVG & Foto"]
    end

    subgraph S2["2. Asset Authoring (Blender 5.2 + Python)"]
        B1["BMesh / Lofting / Airfoil / Subsurf"]
        B2["Pillow + NumPy 4K PBR Textures (BC, Norm, ORM)"]
        B3["Studio Verify Renders (BLENDER_EEVEE)"]
        B4["glTF 2.0 Export (export_yup=True)"]
    end

    subgraph S3["3. Real-Time Engine (Three.js WebGL2)"]
        T1["clayScene (Pastel + Wireframe)"]
        T2["realScene (Golden Morning + Shadows + Fog)"]
        T3["accumTarget (Sub-Sample Motion Blur)"]
        T4["UnrealBloomPass (HDR Threshold 2.75+)"]
        T5["finalMat (Wipe Cyan + ACES Filmic + Vignette)"]
    end

    subgraph S4["4. Capture, Audio & Encode"]
        C1["Chrome Headless CDP (window.seek(t))"]
        A1["Python DSP audio.wav (48 kHz Stereo)"]
        F1["FFmpeg H.264 CRF 17 + AAC 192k + faststart"]
    end

    R1 & R2 & R3 --> B1
    R3 --> B2
    B1 & B2 --> B3 --> B4
    B4 --> T1 & T2
    T2 --> T3 --> T4 --> T5
    T1 --> T5
    T5 --> C1 --> F1
    A1 --> F1
```

---

## Penjelasan Tiap Lapisan

### 1. Pemodelan Prosedural (`bpy` di Blender 5.2)
- **Tidak menumpuk kubus mentah:** geometri dibangun pakai *lofting* profil 2D/airfoil NACA, kurva Bézier, `bmesh.ops`, `SUBSURF`, dan pemodelan simetris (`x -> -x`).
- **Tekstur PBR Tajam (4K/2K):** di-generate lewat Python `Pillow` + `NumPy` (serta rasterisasi SVG resmi lewat Chrome headless transparan) lalu di-*pack* langsung ke dalam file `.glb`.
- **QA Gerbang Blender:** setiap skrip otomatis me-render foto verifikasi studio (`BLENDER_EEVEE`) + mencetak *triangle count*, *bounding box*, dan verifikasi kontak roda `Z = 0.0000 m` sebelum ekspor `.glb`.

### 2. Dual-Scene Three.js WebGL2 (`scene.js`)
- **`clayScene` (Pass 1):** seluruh `.glb` dikloning dan materialnya ditimpa warna *pastel clay* (`#e2a8a0`, `#b8dfd4`, `#c6bddb`, dst.) + aksen *wireframe* `EdgesGeometry` pada Terminal 1 dan Menara ATC.
- **`realScene` (Pass 2):** menggunakan PBR asli `.glb`, `PMREMGenerator` environment map pagi, `PCFSoftShadowMap` `2048×2048` yang frustumnya dinamis mengikuti target kamera, serta tekstur prosedural aspal/apron/rumput/sawah.
- **Shader Komposit (`finalMat`):** kedua scene dirender ke `HalfFloatType` render target terpisah (`NoToneMapping` di renderer), lalu digabung di *fullscreen quad* dengan:
  1. **Scan-line Wipe Cyan** (`uWipe` diagonal `vUv.x * 0.86 + (1.0 - vUv.y) * 0.14`)
  2. **Sub-sample Motion Blur** (`SUB_SAMPLES = 3` khusus saat `20.5–27.0s` / close-up mesin & takeoff)
  3. **HDR `UnrealBloomPass`** dengan *threshold* tinggi (`2.75–3.0`) agar hanya strobe/beacon/sun glint yang bersinar
  4. **ACES Filmic Tone Mapping** + *vignette* + konversi `linearToSRGB`.

### 3. Rendering Deterministik via Chrome CDP (`render_video.mjs`)
- Tidak memakai `requestAnimationFrame`, `THREE.Clock`, atau `getDelta()` saat render headless.
- Server HTTP lokal sementara melayani `/three/`, `/models/`, `/ref_aircraft/`, dan file `scene.html`.
- Node.js mengontrol Chrome headless (`--use-gl=angle --use-angle=d3d11`) lewat WebSocket **Chrome DevTools Protocol (CDP)**:
  - Memanggil `window.seek(f / 30)` secara sinkron untuk setiap frame `f = 0..959`.
  - Memantau `Runtime.exceptionThrown`, `console.error`, dan `Log.entryAdded` (gagal cepat bila ada error WebGL).
  - Mengambil screenshot JPEG (`quality: 95`) dan mem-*pipe* langsung ke `stdin` FFmpeg (`-f image2pipe -vcodec mjpeg`).

### 4. Sintesis Audio Prosedural (`scipy` + `numpy`)
- Dibangun 100% dari kode Python (`make_audio.py` & `make_juanda_audio.py`) pada **`48 kHz` 16-bit stereo PCM**.
- Elemen musik + SFX disinkronkan langsung ke stempel waktu kamera & animasi video (kick/clap/hat 120/126 BPM, supersaw/pluck chords, *breath gap*, *wipe whoosh*, VHF aviation squelch `300–3000 Hz`, dan sintesis mesin RB26 / twin CFM56 *spool-up* + Doppler).
- Peak dinormalisasi tepat ke **`-1.00 dBFS`** (`0` *clipped samples*).

### 5. Encoding Final FFmpeg
- Video: `libx264`, `-preset medium`, `-crf 17`, dikonversi ke `yuv420p` *limited range* BT.709 lewat `-vf scale=...` dan diberi tag warna (lihat [[07-Pelajaran-Teknis-dan-Troubleshooting]] no. 11).
- Audio: `aac`, `-b:a 192k`, `-shortest`, `-movflags +faststart` agar video langsung bisa diputar streaming.

> [!INFO] Kecepatan Render Lokal (Radeon 780M)
> - Mode `--preview` (16 PNG keyframe v3): **`~28 detik`** (`~1,75s/frame`)
> - Mode penuh `960` frame JPEG + pipe FFmpeg H.264: **`~21m 24s`** (`~1,33s/frame`)

Lanjut ke: [[02-Riset-Paper-Repo-dan-Data-GIS]] · [[08-Panduan-Reproduksi-dan-Perintah]].
