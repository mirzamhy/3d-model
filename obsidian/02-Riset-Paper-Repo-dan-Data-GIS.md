---
title: Riset Paper, Repo Open-Source & Data GIS Bandara Juanda
tags:
  - research
  - gis
  - juanda
  - atc
created: 2026-12-22
---

# 02 — Riset Paper, Repo Open-Source & Data GIS

Kembali ke [[Home]] · Sumber lengkap: [RESEARCH.md](file:///C:/Mirza%20Personal/3d-studio-lab/docs/RESEARCH.md), [RESEARCH_JUANDA.md](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/docs/RESEARCH_JUANDA.md), dan [AIRNAV_ATC_SPEC.md](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/docs/AIRNAV_ATC_SPEC.md).

---

## 1. Paper Ilmiah Procedural 3D Modeling (2023–2026)

| Paper | Venue / arXiv | Teknik yang Diterapkan di Proyek Ini |
| :--- | :--- | :--- |
| **Infinigen** | CVPR 2023 | Generator prosedural `bpy` + Shader Nodes + *constraint layout*. |
| **3D-GPT** | `arXiv:2310.12945` | Pemecahan tugas multi-agent (*conceptualization* → *modeling*). |
| **SceneCraft** | ICML 2024 | Blueprint numerik spasial + *VLM critique loop* + fungsi helper reusable. |
| **BlenderAlchemy** | ECCV 2024 | Iterasi edit berbasis referensi visual target. |
| **CADCodeVerify** | ICLR 2025 | Pertanyaan verifikasi biner ya/tidak terhadap hasil render multi-sudut. |
| **BlenderGym** | CVPR 2025 | *Inference-time verification scaling*: inspeksi visual berulang jauh lebih berdampak daripada sekali generate. |
| **LL3M** | `arXiv:2508.08228` | Multi-agent `bpy` menargetkan BMesh, modifier & shader node, serta guard versi Blender. |
| **MeshCoder** | `arXiv:2508.14879` | Dekomposisi semantik memakai *sweep*, *lofting*, *bevel*, & *boolean*. |

## 2. Repo Open-Source & Sumber Model `.glb` Gratis
- **Blender / Procedural:** `princeton-vl/infinigen`, `ahujasid/blender-mcp`, `SpatiaOS/Procedura`, `ProfRino/Blender-MCP-Assembly-Skill`, `wrong-nebula/sculta`.
- **Headless Three.js-to-Video:** Remotion + `@remotion/three`, Vawe (`@vawe/cli`), `webgl2video`, serta pola kustom **CDP + `window.seek(t)` + FFmpeg** yang akhirnya dipakai di proyek ini.
- **Asset `.glb` Gratis:** Khronos `glTF-Sample-Assets` (`ToyCar.glb`), Three.js Examples (`ferrari.glb`, `RobotExpressive.glb`), Poly Haven API (CC0 HDRI/tekstur), Poly Pizza, Kenney.nl, Quaternius.

---

## 3. Cara Mengambil Data GIS & Citra Satelit Asli Juanda (`WARR / SUB`)

### A. Citra Satelit Publik — Esri World Imagery (Tanpa API Key)
Digunakan via skrip [fetch_juanda_satellite.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/fetch_juanda_satellite.py) dan [fetch_airnav_atc_refs.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/fetch_airnav_atc_refs.py):

```text
https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}
```

- **`z=15` (~4,8 m/px):** overview seluruh kompleks Juanda (`sat_juanda_overview.jpg`).
- **`z=17` (~1,2 m/px):** 4 zoom detail Terminal 1, Terminal 2, ATC/Cargo, & threshold RWY 28 (`sat_juanda_zones.jpg`).
- **`z=19` (~0,30 m/px):** zoom sub-meter tepat di atas atap Menara ATC 63 m, Gedung AOB, dan `Gedung Radar` (`sat_z19_airnav_sheet.jpg`).
- Semua petak JPEG `256×256` diunduh dan dijahit otomatis memakai `Pillow (PIL)`.

![[attachments/sat_juanda_zones.jpg]]

### B. Data Vektor Bangunan & Taxiway — OpenStreetMap Overpass API
Digunakan via [fetch_osm_juanda_detailed.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/fetch_osm_juanda_detailed.py) → **`1.311` elemen** (`1.000` poligon bangunan + `22` taxiway bernomor):
- **North Taxiways:** `N1`, `N2`, `N3N`, `N3S`, `N4`, `N5N`, `N5S`, `N6`, `N7`, `N8`, `N9`, `N10`, `NP1`, `NP2`.
- **South Taxiways:** `S1`, `S2`, `S3`, `S4`, `S5`, `S6`, `SP1`, `SP2`.
- **Sistem koordinat lokal:** Origin `(0, 0)` di titik tengah RWY 10/28 (`-7.379827, 112.786769`), diputar `+9.26°` agar landasan sejajar sumbu lurus.

![[attachments/juanda_detailed_blueprint.png]]

### C. Temuan Penting dari Verifikasi `z=19` & 28 Foto Wikimedia Commons

> [!IMPORTANT] Koreksi `Gedung Radar`
> Dari citra satelit **`z=19` (~0,30 m/px)**, `Gedung Radar` di sebelah timur T1 (`1389.6, 849.4 m`) **BUKAN kubah radome bola putih**, melainkan **gedung operasi beton abu-abu datar + menara kisi baja merah-putih** di dalam kompleks berpagar!

![[attachments/sat_z19_airnav_sheet.jpg]]

### D. Standar ICAO Annex 14 (`RWY 10/28`: `3.000 × 45 m`) & Frekuensi `WARR`
- **Marka Runway:** 100 m stopway *chevron* kuning, 12 *piano keys* (`30 × 1,8 m`), angka `10` & `28`, *aiming point* `400 m`, 6 pasang TDZ tiap `150 m`, bekas karet ban, PAPI 4 lampu, HIRL edge lights, dan rambu taxiway menyala (`N5 | 28-10`).
- **Frekuensi Radio Asli `WARR`:**
  - `ATIS`: **`128.2 MHz`**
  - `Juanda Ground`: **`118.9 MHz`** *(alt `119.15`)*
  - `Surabaya Tower`: **`118.3 MHz`** *(sec `118.1`)*
  - `Surabaya Approach`: **`125.1 MHz`**

Lanjut ke: [[04-Proyek-Bandara-Juanda-3D-Assets]].
