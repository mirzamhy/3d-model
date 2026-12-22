---
title: Proyek Skyline GT-R R34 & WALL-E
tags:
  - skyline
  - walle
  - blender
  - threejs
created: 2026-12-22
---

# 03 — Proyek Nissan Skyline GT-R R34 & WALL-E

Proyek pembuka yang membuktikan seluruh pipeline lokal **Blender 5.2 → Three.js WebGL2 → Chrome CDP → FFmpeg** bisa menghasilkan reel otomotif sinematik setara contoh IG.

Kembali ke [[Home]] · Lihat [[01-Arsitektur-Pipeline-3D-Video]].

---

## 1. Aset 3D Prosedural yang Dibangun

| Aset | Skrip Builder | Output `.glb` | Ukuran | Catatan |
| :--- | :--- | :--- | :---: | :--- |
| **Skyline R34 Real** | [build_r34.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/build_r34.py) | [skyline_r34.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/skyline_r34.glb) | `4,09 MB` | Livery silver-biru 2F2F, pelat `BNR 34`, kaliper Brembo emas |
| **Skyline R34 Clay** | idem | [skyline_r34_clay.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/skyline_r34_clay.glb) | `3,32 MB` | Versi *clay pastel* untuk Pass 1 |
| **WALL-E** | [build_walle.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/build_walle.py) | [walle.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/walle.glb) | `8,34 MB` | Sudah ber-rig: 26 sendi, digerakkan lewat [walle_rig.js](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/walle_rig.js). Contoh pose: `rig_test.html` |

---

## 2. Video Final: `skyline_r34_reel.mp4` (`20.000s`, 9:16)

- **File Output:** [skyline_r34_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/skyline_r34_reel.mp4) (`720×1280`, `30 fps`, `600` frame, `16,95 MB`, `7,11 Mbps`).
- **Audio:** [audio.wav](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/audio.wav) — `20.000s`, peak `-1.00 dBFS`, 126 BPM (kick/snare/cowbell) + suara hujan + hum mesin RB26, dibuat lewat [make_audio.py](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/make_audio.py).

![[attachments/skyline_verify_strip.png]]

### Struktur 13 Shot
- **`0.00–7.60s` (Pass 1 — Pastel Clay):** Viewport *clay pastel* dengan jalanan looping, hutan low-poly, dan overlay intro `Blender → Three.js` yang hilang otomatis sebelum `3.1s`.
- **`7.60s` (Beat Drop):** Kamera terkunci di sudut 3/4 depan kiri dengan *flash* + *impact shake* tepat pada downbeat 126 BPM.
- **`7.60–20.00s` (Pass 2 — Rainy Forest):** Aspal basah reflektif (`Reflector` + 9-tap blur vertikal + AO), hujan, *beam* lampu depan volumetrik, semprotan air roda, *motion blur* 3 *sub-sample* fokus di putaran velg dengan kaliper Brembo emas tetap tajam, sampai *drone top-down* finale.

### Iterasi Perbaikan Visual (3x Preview)
1. **Pass 1:** Kamera dimundurkan agar bodi utuh dalam frame 9:16; *threshold* bloom dinaikkan (`0.90 → 2.25`) agar lampu & kap tidak silau (*blown-out*); `Reflector` di-update 1× per frame.
2. **Pass 2:** `clearcoatRoughness` dilembutkan & *threshold* bloom dinaikkan ke **`3.0`** untuk menghilangkan titik putih kotak di atap/kap.
3. **Pass 3:** Blur refleksi vertikal diperhalus jadi **9-tap rapat** (bebas titik putus) dan garis hujan dekat lensa dibersihkan.

---

> [!TIP] Hubungan ke Proyek Juanda
> Keberhasilan teknik dual-scene Clay → Real, *threshold* bloom HDR tinggi, *sub-sample* motion blur, dan pipeline CDP → FFmpeg di video Skyline inilah yang kemudian dipakai ulang dan diperluas dengan **swarm 4 sub-agent** pada proyek Bandara Juanda.
