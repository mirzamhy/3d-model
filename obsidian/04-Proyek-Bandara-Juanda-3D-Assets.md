---
title: Aset 3D Bandara Juanda (Swarm 4 Sub-Agent)
tags:
  - juanda
  - blender
  - atc
  - swarm
created: 2026-12-22
---

# 04 — Aset 3D Bandara Internasional Juanda (`10 .GLB`)

Seluruh kompleks Bandara Internasional Juanda (`WARR / SUB`) dibangun secara paralel oleh **4 sub-agent spesialis** di **Blender 5.2**, lalu ditambah `airport_life.glb` pada iterasi v2.

Kembali ke [[Home]] · Referensi GIS di [[02-Riset-Paper-Repo-dan-Data-GIS]] · Pesawat hero di [[05-Garuda-B737-4K-Livery-dan-Geometri]].

---

## 1. Ringkasan 10 File `.GLB` & Skrip Builder

| File `.glb` | Ukuran | Skrip Python (`bpy`) | Isi & Detail Utama |
| :--- | :---: | :--- | :--- |
| [terminal1_juanda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/terminal1_juanda.glb) | `6,15 MB` | [build_juanda_terminals.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_juanda_terminals.py) | Atap Joglo raksasa + 4 Limasan terakota, signage merah **`BANDAR UDARA INTERNASIONAL JUANDA`**, 9 garbarata + bogie, kanopi *drop-off* kisi kayu |
| [terminal2_juanda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/terminal2_juanda.glb) | `5,52 MB` | idem | 3 *hall* atap gelombang perak ber-*V-column*, *curtain wall* kaca, 6 garbarata, plakat `TERMINAL 2 · INTERNASIONAL` |
| [juanda_landmarks.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/juanda_landmarks.glb) | `9,38 MB` | idem | Masjid At-Taqwa, Otoritas Bandara Wil. III (6 lt), Grha Satu, 2 gudang kargo |
| [gse_props.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/gse_props.glb) | `364 KB` | idem | Tiang *floodlight* apron (`~30 m`), pushback tug, tangga boarding, truk JET-A1, windsock |
| [atc_tower_juanda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/atc_tower_juanda.glb) | `4,07 MB` | [build_atc_tower.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_atc_tower.py) | **63 m** atap / **70,58 m** spire, AOB limasan kembar, 4-alur vertikal, 2 *cage* besi merah, kaca VCR 16 panel miring 15° ber-interior konsol + SMR, `Aerodrome_Beacon` berputar |
| [gedung_radar.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/gedung_radar.glb) | `2,22 MB` | idem | Gedung operasi beton abu-abu datar + menara kisi baja merah-putih + `Radar_Scanner` berputar |
| [south_smr_tower.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/south_smr_tower.glb) | `660 KB` | idem | Menara sekunder Selatan/TNI-AL + bilah `SMR_Bar` berputar |
| [b737_garuda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/b737_garuda.glb) | `6,63 MB` | [build_b737_garuda.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_b737_garuda.py) | Hero Garuda Indonesia B737-800 (`PK-GNI`), **4K livery resmi**, 81.978 tris, mesin CFM56 bulat |
| [airport_life.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/airport_life.glb) | `992 KB` | [build_airport_life.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_airport_life.py) | Marshaller (`Arm_L`/`Arm_R` artikulasi), teknisi oranye/kuning, petugas ATC, penumpang ber-koper, bus apron, follow-me car, traktor bagasi + gerobak, belt loader, hi-lift catering, GPU cart, taksi biru/MPV/SUV, gantry jalan T1, rambu `N5 | 28-10`, rumah kampung |
| *Referensi awal* | — | — | `B737_nologo.glb` & `A320_nologo.glb` *(diganti di v3 oleh kloning `b737_garuda.glb` ber-livery 2K Lion Air & Citilink)* |

---

## 2. Terminal 1 & Terminal 2

### Terminal 1 (Domestik — Atap Joglo Ikonik)
![[attachments/t1_airside.png]]

### Terminal 2 (Internasional — Atap Gelombang Perak)
![[attachments/t2_3q.png]]

---

## 3. Menara ATC AirNav Indonesia Surabaya (`63 m`)

Blueprint elevasi dikalibrasi dari foto Wikimedia dan citra satelit `z=19`:
- **`0–9 m`:** Podium beton krem AOB + **2 sayap limasan terakota simetris**, ventilasi kisi kuning, dan papan biru **`AirNav Indonesia`** (`#135EA4`).
- **`9–46 m`:** Batang oktagonal ramping (`~6 m`), **4 alur vertikal gelap**, 10 sambungan panel pracetak, ~11 celah jendela tangga.
- **`46–63 m`:** 3 tingkat *flare* bertumpuk, **2 keranjang perawatan besi merah**, **kaca VCR 16 panel miring keluar 15°** anti-silau berisi konsol ATCO & layar radar SMR hijau-hitam menyala.
- **`63–70,58 m`:** Tiang VHF/penangkal petir, lampu obstruksi merah, & *aerodrome beacon* hijau-putih berputar.

![[attachments/atc_tower_juanda_blueprint.png]]

![[attachments/atc_full.png]]

Lanjut ke: [[05-Garuda-B737-4K-Livery-dan-Geometri]].
