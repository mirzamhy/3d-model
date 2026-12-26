---
title: Proyek UNAIR Kampus C (MERR-C)
tags: [unair, arsitektur, model-3d, blender, osm]
created: 2026-12-25
---
# 25 — Proyek UNAIR Kampus C (MERR-C)

Masterplan 3D kompleks **Universitas Airlangga Kampus C (MERR-C, Mulyorejo, Surabaya)** berdasarkan data OpenStreetMap, citra satelit, dan foto lapangan, lengkap dengan 5 gedung hero berdetail tinggi serta standar inspeksi 4-gate.

Kembali ke [[Home]] · Referensi: [[Ref-UNAIR-Kampus-C]] · Papan referensi: [[16-Papan-Referensi]] · Katalog: [[22-Katalog-Model-3D-dan-Manajemen-Proyek]]

![[attachments/unair/masterplan_v3_udara.jpg]]

## Skala & Data Masterplan

- **Origin lokal `(0, 0)`:** `-7.266296, 112.785965`
- **Luas poligon kampus (OSM):** `612.835 m²` (±61,3 Ha), bentang `808,8 m` (T–B) × `1.007,8 m` (U–S)
- **Statistik elemen OSM:** `2.841` elemen total, `56` gedung di dalam poligon kampus (`34` bernama), `6` badan air termasuk **Danau Cinta** (`13.051 m²`), `16` area hijau, dan `10` area parkir
- **Dossier produksi:** [DOSSIER_UNAIR_KAMPUS_C.md](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/DOSSIER_UNAIR_KAMPUS_C.md)

## Hasil Utama & Pratinjau Gedung

![[attachments/unair/rektorat_masjid.jpg]]

![[attachments/unair/nano_nani_acc.jpg]]

| Aset | Ukuran GLB | File GLB | Skrip Builder |
| :--- | :---: | :--- | :--- |
| **Masterplan Kampus C (Penuh)** | `49,42 MB` | [unair_kampus_c_full.glb](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/unair_kampus_c_full.glb) | [build_unair_kampus_c.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/build_unair_kampus_c.py) |
| **Gedung Rektorat UNAIR** | `17,43 MB` | [rektorat_unair_detail.glb](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/rektorat_unair_detail.glb) | [rektorat_unair.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/rektorat_unair.py) |
| **Masjid Ulul 'Azmi** | `11,60 MB` | [masjid_ulul_azmi_detail.glb](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/masjid_ulul_azmi_detail.glb) | [masjid_ulul_azmi.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/masjid_ulul_azmi.py) |
| **GKB NANO (FTMM)** | `31,64 MB` | [gkb_nano_detail.glb](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/gkb_nano_detail.glb) | [gkb_nano.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/gkb_nano.py) |
| **Gedung NANI (Farmasi)** | `32,80 MB` | [gedung_nani_detail.glb](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/gedung_nani_detail.glb) | [gedung_nani.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/gedung_nani.py) |
| **Airlangga Convention Center (ACC)** | `29,49 MB` | [acc_unair_detail.glb](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/acc_unair_detail.glb) | [acc_unair.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/gedung/acc_unair.py) |

*Versi ringan tiap blok gedung juga tersedia di folder [buildings/](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/buildings) (`acc_unair.glb`, `gkb_nano_ftmm.glb`, `itd_unair.glb`, `masjid_ulul_azmi.glb`, `rektorat_unair.glb`, `rsua_unair.glb`). Berkas referensi mentah, cache tekstur, dan render per sudut disimpan lokal di luar repositori.*

## Revisi 26 Desember 2026

![[attachments/unair/masterplan_v3_danau.jpg]]

![[attachments/unair/masterplan_v3_menara.jpg]]

- Lima gedung detail kini terpasang di *masterplan*. Sebelumnya *masterplan* hanya berisi blok sederhana.
- Rektorat, NANI, NANO, ACC, dan kerawang masjid dibetulkan mengikuti foto dan satelit.
- FST, FKM, FKH, dan Kahuripan sebelumnya hilang karena tersimpan sebagai relasi di OSM. Sekarang sudah ada.
- Letak 1.841 pohon dan warna atap dibaca dari citra satelit lewat [olah_kampus_c.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/olah_kampus_c.py).
- Plaza Garuda Mukti, gerbang utama, dan lapangan olahraga dipindah ke letak sebenarnya.
- Render ulang: [render_kampus_c.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/models/render_kampus_c.py). Sumber foto dan data: [THIRD_PARTY_NOTICES.md](file:///C:/Mirza%20Personal/3d-studio-lab/THIRD_PARTY_NOTICES.md).
- Bagian yang masih taksiran tercatat di [QA_CHECKLIST_GEDUNG.md](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/QA_CHECKLIST_GEDUNG.md).

## QA Checklist 4-Gate & *Post-Mortem*

Evaluasi cacat awal pada Gedung Rektorat (jurai melayang, puncak atap terpotong, *overlap* jendela belakang, medali tertutup *cornice*, jumlah bendera `16` seharusnya `17`, dan kalibrasi warna AgX) dibakukan menjadi prosedur wajib di [QA_CHECKLIST_GEDUNG.md](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/QA_CHECKLIST_GEDUNG.md):

1. **Gate 1 — Audit referensi & satelit:** cocokkan koordinat OSM dan foto multi-sudut, serta hitung eksplisit elemen berulang sebelum menulis geometri.
2. **Gate 2 — Standar tekstur PBR & vegetasi:** gunakan tekstur PBR `_d/_n/_r` + AO terkalibrasi AgX, *interior backing* gelap di balik kaca, dan aset vegetasi detail (`models/kota/glb_v2/`).
3. **Gate 3 — Inspeksi visual 360°:** render depan, 3/4, timur, barat, belakang, serta *crop* dekat pintu/atap untuk memastikan tidak ada geometri melayang atau *z-fighting*.
4. **Gate 4 — Verifikasi teknis GLB:** periksa struktur biner GLB, tekstur terkemas, dan tampilan akhir dari semua sudut.
