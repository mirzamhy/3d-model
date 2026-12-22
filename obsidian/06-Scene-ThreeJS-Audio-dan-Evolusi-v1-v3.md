---
title: Scene Three.js, Evolusi v1–v3, Storyboard & Audio 32s
tags:
  - juanda
  - threejs
  - audio
  - storyboard
created: 2026-12-22
---

# 06 — Scene Three.js, Evolusi v1→v3 & Audio Prosedural 32s

Kembali ke [[Home]] · File kode: [scene.html](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/scene.html), [scene.js](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/scene.js), [make_juanda_audio.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/make_juanda_audio.py), [render_video.mjs](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/render_video.mjs).

---

## 1. Evolusi Tiga Versi Video Juanda

| Fitur | v1 (24s) | v2 (32s Draft) | v3 Final (32s + 4K + Mesin Bulat) |
| :--- | :--- | :--- | :--- |
| **Durasi / Frame** | `24.0s` (`720` frame) | `32.0s` (16 PNG draft) | **`32.0s` (`960` frame)** |
| **Transisi Clay → Real** | Cut cepat `8.0s` | *Scan-line wipe* cyan `7.50–8.85s` di T1 | *Scan-line wipe* cyan + aksen *wireframe* T1 & ATC |
| **Pencahayaan** | Pagi cerah datar | Pagi cerah + awan lembut | **Golden Morning `06:30 WIB`** (`~19°` elevation + kabut pagi) |
| **Filtering Tekstur GLB** | Default (`1x`) | Default (`1x`) | **`anisotropy = 16x`** di semua 9 GLB |
| **Boulevard & Drop-Off** | Jalan kosong | Gantry + palem + penumpang | + **12 mobil + 2 bus** di jalur luar, kanstin hitam-putih, bollard, rumput 1K |
| **Plaza AirNav** | Beton polos | Beton polos | **2 bendera berkibar**, bundaran bougainvillea, *Pos Satpam*, 4 mobil dinas, staf berseragam putih |
| **Apron & Armada** | Pesawat *nologo* polos | Marshaller + GSE | **Kabel kuning GPU**, tug + towbar, *contact shadow*, **B737 Lion & Citilink 2K** |
| **Sawah & Finale** | Kotak datar | 4 warna sawah | Sawah organik + air zaitun/bibit padi, **palem di pematang**, 2 klaster kampung + masjid, gunung Penanggungan/Arjuno |
| **Efek Aviasi** | Roda *retract* | Strobe/beacon | + *heat shimmer* CFM56, landing light flare, jet-blast *micro-shake*, subtitle **`TWR 118.3`** |

---

## 2. Alur Timeline 11 Shot (`0.0s – 32.0s`)

| Waktu | Fase | Shot & Fokus Visual |
| :---: | :---: | :--- |
| `0.00–3.80s` | **CLAY** | Wide sweep Terminal 1 + *wireframe* arsitektur + intro **`Claude + Blender` dicoret → `Gemini Neon + Three.js`** |
| `3.80–6.20s` | **CLAY** | Crane orbit ke **Menara ATC AirNav 63 m** + pohon pastel + *wireframe* |
| `6.20–10.10s` | **WIPE → REAL** | Lock-on T1 (`6.2–7.5s`) → **Cyan Scan-line Wipe** (`7.5–8.85s`) → Real T1 Joglo & papan merah (`8.85–10.1s`) |
| `10.10–11.45s` | **REAL** | *Drop-off* & Boulevard ramai (taksi biru, MPV, bus, gantry `TERMINAL 1`, kanstin, palem, penumpang) |
| `11.45–14.60s` | **REAL** | North Apron: Garuda 4K, kabel GPU kuning, tug, *baggage train*, *marshaller* melambaikan stik oranye |
| `14.60–16.25s` | **REAL** | Low-angle 3/4 Plaza AirNav: papan biru, bendera berkibar, bundaran, *Pos Satpam*, mobil dinas, staf putih |
| `16.25–18.40s` | **REAL** | Crane ke kabin VCR 16 panel + petugas + layar SMR + subtitle **`TWR 118.3`** (`16.5–19.6s`) |
| `18.40–20.80s` | **REAL** | Line-Up **RWY 28** + TOGA spool-up + landing light + *Follow-Me car* + rambu `N5 | 28-10` |
| `20.80–23.00s` | **REAL** | Close-up **CFM56 bulat murni** (`DANGER / JET INTAKE`) + spinner spiral + *motion blur* + *jet-blast shake* |
| `23.00–25.60s` | **REAL** | Spotting pan melintasi T1 Joglo & armada Lion/Citilink/Garuda |
| `25.60–28.40s` | **REAL** | *Vr Rotate* **full bodi 39,5 m** tanpa terpotong di atas RWY 28 |
| `28.40–32.00s` | **REAL** | `GEAR UP` di atas apron kargo → finale sawah reflektif, kampung, gunung pagi, matahari emas & *fade-out* |

---

## 3. Sistem HTML Draft Storyboard (Cepat Sebelum Render Penuh)

Agar tidak membuang ~21 menit render penuh sebelum visual disetujui, ditambahkan alur review **28 detik**:
1. Jalankan `node render_video.mjs --preview` → menghasilkan 16 PNG keyframe di `preview_frames_v3/`.
2. Skrip Python menjahit contact sheet `draft_sheet_v3_1.png` & `draft_sheet_v3_2.png`.
3. Membuat `draft_storyboard_v3.html` (lightbox klik-untuk-zoom resolusi penuh) & `draft_storyboard_v3_inline.html` (ringkas `< 512 KB`, aman tema terang/gelap untuk inline T3 Code).

![[attachments/draft_sheet_v3_1.png]]

![[attachments/draft_sheet_v3_2.png]]

---

## 4. Desain Audio Prosedural 32.000s (`make_juanda_audio.py`)

- **Spesifikasi:** `48.000 Hz`, `1.536.000` sample exact (`32.000s`), 16-bit stereo PCM, **Peak `-1.00 dBFS`**, **RMS `-12.55 dBFS`**, **`0` clipped samples**.
- **Struktur 120 BPM (`BEAT = 0.50s`, `BAR = 2.00s`):**
  - `0.00–7.50s`: Pulse *minimal tech-house* lembut + VHF radio squelch cues (`2.40s`, `5.80s`) + *riser* turbin (`4.00–7.50s`).
  - `7.52–7.70s` & `7.70–8.02s`: *Breath gap* hening + ***wipe whoosh* stereo** menyapu kiri→kanan ke downbeat `8.00s`.
  - `8.00–31.60s`: 12 bar progresif *uplifting* (`Fmaj7 → G6 → Em7 → Am9`), *sidechain*, *ping-pong delay*, & reverb ringan.
  - `8.50–18.40s`: Ambient *idle turbine hum* bandara halus.
  - `16.55–18.20s`: **VHF ATC clearance squelch** (`300–3000 Hz`) sinkron dengan subtitle **`TWR 118.3`** + *pre-takeoff lift riser* (`17.20–18.40s`) + *impact* (`18.40s`).
  - `18.40–32.00s`: **Twin-CFM56 Takeoff** — TOGA *spool-up* (`850 → 2420 Hz`, `18.4–21.4s`), raungan *exhaust* (`60–950 Hz`, `21.4–26.2s`), *air rush* liftoff (`26.2–27.8s`), & *Doppler pullback* sampai *cosine fade-out* `31.20–32.00s`.

---

## 5. Verifikasi Final Hasil Encode MP4

![[attachments/mp4_verify_strip_v3.png]]

Lanjut ke: [[07-Pelajaran-Teknis-dan-Troubleshooting]].
