---
title: Ref-UNAIR-Kampus-C
tags: [referensi, arsitektur, kampus, surabaya, osm]
created: 2026-12-24
---
# Ref-UNAIR-Kampus-C

Kembali ke [[16-Papan-Referensi]]

Referensi spasial, ortofoto satelit, metrik OSM, dan panduan arsitektur untuk membangun model 3D penuh **Universitas Airlangga (UNAIR) Kampus C (MERR-C, Mulyorejo, Surabaya)**.

## Berkas Referensi Utama
Semua berkas mentah dan hasil unduhan disimpan di luar vault agar vault tetap ringan:
* **Dossier Lengkap Produksi 3D:** [DOSSIER_UNAIR_KAMPUS_C.md](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/DOSSIER_UNAIR_KAMPUS_C.md)
* **Blueprint CAD Metrik (OSM):** [unair_c_blueprint.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_blueprint.png)
* **Metrik JSON (34 gedung bernama + 56 gedung dalam kampus):** [unair_c_metrics.json](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_metrics.json)
* **Data OSM Mentah (2.841 elemen):** [osm_unair_c_full.json](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/osm_unair_c_full.json)
* **Satelit Overview (z=16):** [sat_unair_c_overview.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/sat_unair_c_overview.jpg)
* **Satelit 4 Zona Detail (z=18):** [sat_unair_c_zones.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/sat_unair_c_zones.jpg)
* **Lembar Google Street View (12 Sudut, 2024–2026):** [unair_c_streetview_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_streetview_sheet.png)
* **Satelit Google Maps 2026:** [01_gmaps_sat_2026_overview.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/streetview/01_gmaps_sat_2026_overview.png)
* **Lembar 10 Close-Up Street View User:** [unair_c_user_refs_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_user_refs_sheet.png)
* **Lembar Keyframes 3 Video YouTube Kampus C (2024–Des 2025):** [vid1_part1_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos/vid1_part1_sheet.jpg) · [vid1_part2_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos/vid1_part2_sheet.jpg) · [vid3_keyframes_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos/vid3_keyframes_sheet.jpg)
* **Lembar Foto Wikimedia Commons:** [unair_c_photos_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_photos_sheet.png)

## Ringkasan Geografis & Skala
* **Origin Lokal `(0, 0)`:** `-7.266296, 112.785965`
* **Luas Poligon Kampus C:** `612.835 m²` (±61,3 Ha) — bentang `808,8 m` (E–W) × `1.007,8 m` (N–S)
* **Posisi terhadap MERR:** Membentang di **sebelah timur** Jl. Dr. Ir. H. Soekarno (MERR)
* **Landmark Hero (6 prioritas):**
  1. **Gedung Rektorat UNAIR** (`6L`, `78×75 m`) — atap limasan/joglo merah-terakota, fasad putih-navy, plaza bendera menghadap Danau Cinta
  2. **Danau Cinta UNAIR** (`13.051 m²`, `128×150 m`) + **Masjid Ulul 'Azmi** (`3L`, kubah & marmer putih)
  3. **GKB NANO (FTMM)** & **Fakultas Farmasi (Gedung NANI)** — menara kembar `10L` (`58,7×52,0 m`) bergaya *green & smart building*
  4. **Airlangga Convention Center (ACC)** (`2L`, `109×95,5 m`) — atap metal poligonal biru-perak
  5. **RS Universitas Airlangga (RSUA)** (`7–8L`, `147×84 m`) & **RSKI** (`7L`)
  6. **Gugus Fakultas Courtyard Terakota** — FST (`9.586 m²`), FKM (`6.445 m²`), FKH (`5.927 m²`), ITD (`5.912 m²`), Kahuripan (`3.620 m²`), FKp (`3.061 m²`)

## Skrip Pembaruan Referensi
```powershell
python unair-kampus-c\references\fetch_osm_unair_c.py
python unair-kampus-c\references\fetch_unair_c_satellite.py
python unair-kampus-c\references\fetch_unair_c_photos.py
```
