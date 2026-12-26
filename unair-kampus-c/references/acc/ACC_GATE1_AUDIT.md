# Gate 1 Visual & Metric Audit — Gedung #4: Airlangga Convention Center (ACC) UNAIR

> Foto, potongan video, dan citra satelit yang disebut di sini milik pihak lain dan hanya tersimpan di laptop, tidak ikut di repositori. Sumbernya ada di `THIRD_PARTY_NOTICES.md`.

- **OSM Way ID:** `119517918` (`48` unique vertices / `49` raw closed ring)
- **Coordinates:** `(-7.264583, 112.783829)` · local campus center `(-236.05, 192.29)`
- **Bounding Box (local m):** `X = [-54.68, +54.32]` (`109.00 m`) × `Y = [-46.15, +49.36]` (`95.51 m`)
- **Shoelace Area:** `6,878.5 m²`
- **Satellite Basis:** Google Satellite Zoom 20 ©2026 (`49/49` tiles, `1792×1792 px`, `0.1481 m/px`, `265.4 × 265.4 m`)
  - Raw: `references/acc/sat_z20_acc.jpg`
  - OSM Overlay: `references/acc/sat_z20_acc_osm_overlay.jpg`
  - Roof Comparison Crop (2026 vs Aug 2024): `references/acc/sheets/roof_geometry_audit.jpg`
  - Exact Local Vertices JSON: `references/acc/acc_osm_vertices_local_m.json`

---

## 1. Koreksi Geometri Utama (Temuan Kritis Gate 1)

> **Catatan Penting:** Banyak artikel web menyebut ACC berbentuk *"segi enam (hexagonal)"*, dan citra satelit lama (`zoneA`) yang kurang tajam sempat terlihat seperti *"segi delapan (octagonal)"*.
> **Fakta 100% terverifikasi dari Google Satellite z=20 ©2026 + UNAIRTV Drone (Agu 2024) + OSM 48-titik:**
> **Atap utama ACC adalah PENTAGONAL / SEGILIMA BERATURAN (`5` sisi, sudut putar tepat `72.0°`)** dengan **`5` chamfer sudut (`~7.0–7.5 m`)**!

Verifikasi bearing 5 sisi utama dari `acc_osm_vertices_local_m.json` (`0° = Utara`, `90° = Timur`):
| Sisi | Segmen OSM | Panjang | Bearing | Selisih Sudut |
|---|---|---:|---:|---:|
| Utara (Belakang) | `28 → 29` | `44.46 m` | `89.6°` | — (hampir tepat Timur–Barat) |
| Timur–Timur Laut (Sayap Ekspansi 2024) | `34 → 35` | `36.79 m` | `161.1°` | `+71.5°` (`≈ 72°`) |
| Tenggara (Paviliun Utama SE) | `41 → 42`, `44 → 45` | `17.75 / 20.69 m` | `144.2°` / normal `234.2°` | `+73.1°` (`≈ 72°`) |
| Barat Daya (Sayap Retail & Kanopi SW) | `8 → 9`, `10 → 11` | `17.83 / 10.41 m` | `305.2°` / normal `214.9°` | `+71.0°` (`≈ 72°`) |
| Barat–Barat Laut (Drop-off VIP MERR) | `16 → 17`, `19 → 20` | `12.01 / 12.09 m` | `17.3°` / normal `287.4°` | `+72.1°` (`≈ 72°`) |

---

## 2. Daftar Sumber Video Internet & Foto Resmi Terverifikasi

### A. Video Internet yang Berhasil Diunduh & Diaudit (Tier-1)
| Slug | Sumber / Channel | Tanggal Upload | Durasi | Resolusi | URL YouTube | Timestamp ACC & Isi Utama |
|---|---|---|---:|---:|---|---|
| `acc03_x4AGuZXXnoY` | Universitas Airlangga (UNAIRTV) | 2024-08-06 | `4:05` | `1280×720` | https://www.youtube.com/watch?v=x4AGuZXXnoY | `00:19`, `00:25`, `00:31` (drone atap 5 sisi + Plaza Airlangga + drop-off Barat), `00:48` (pendekatan MERR/SW + konstruksi 2024), `02:00` (portal kaca granit hitam VIP Barat), `02:11` (sayap SW renovasi), `02:23` (top-down VIP & sayap Timur konstruksi) |
| `acc12_MYmZxUChCH4` | abbad skycity | 2021-07-15 | `8:23` | `1280×720` | https://www.youtube.com/watch?v=MYmZxUChCH4 | Drone kompilasi UNAIR 2021 (catatan: frame `01:16` adalah Masjid Nuruzzaman Kampus B, `08:01` adalah Kampus B — disaring keluar dari `best_frames`) |
| `acc06_MGB0BJyUoio` | Terbang Lagi | 2025-12-23 | `17:20` | `1280×720` | https://www.youtube.com/watch?v=MGB0BJyUoio | Drone DJI NEO area Rektorat–Danau; siluet atap ACC tampak jauh di `11:13–12:18` |
| `acc11_OXSVEXPdElw` | Dani Dolan22 | 2025-08-28 | `7:51` | `1280×720` | https://www.youtube.com/watch?v=OXSVEXPdElw | `03:15`, `03:27` (konteks jalan MERR tepat di depan **Plaza Airlangga** sebelah Utara ACC) |
| `acc10_BNg7fz4XylU` | Universitas Airlangga (UNAIRTV) | 2024-10-16 | `3:07` | `1280×720` | https://www.youtube.com/watch?v=BNg7fz4XylU | Interior utama ACC saat Opening Ceremony PIMNAS 37 (panggung, tribun, plafon) |
| `acc04_8P97TsAsG_o` | D4RU | 2025-01-18 | `1:20` | `1280×720` | https://www.youtube.com/watch?v=8P97TsAsG_o | Drone area parkir / GKB NANO (tidak menampilkan ACC) |

### B. Video Lokal Kampus C (Re-audit Rapat)
| File Lokal | Channel / Judul | Tanggal | URL Asli | Timestamp ACC & Isi Utama |
|---|---|---|---|---|
| `vid1_Zc7G8SoOGIs.mp4` | MUHAMMAD RAZIF ARSYAD — *Walking Tour Kampus C* | 2024-12-29 | https://www.youtube.com/watch?v=Zc7G8SoOGIs | `01:36` (sayap putih + atap), `01:39` (portal utama SE), `01:42` (kanopi miring + huruf `AIRLANGGA CONVENTION CENTER` + medali UNAIR), `01:45` (pilar gelap), `01:48–01:51` (profil puncak), `03:17–03:29` (tangga amfiteater), `03:53–04:29` (auditorium utama kuning-biru), `04:41–04:50` (Hall baru gelombang biru-kayu) |
| `vid3_BECoy7Vs0Ys.mp4` | Nindya Kalyana — *Walking Tour Kampus C* | 2025-12-16 | https://www.youtube.com/watch?v=BECoy7Vs0Ys | `01:31–01:34` (pintu kaca otomatis granit hitam VIP Barat + 3 stiker logo UNAIR), `01:37–01:40` (`UNAIR STORE` & `BSI` di bawah atap segilima), `01:43` (pandangan ke fasad diagrid Plaza Airlangga di seberang), `01:46` (sudut 2L sayap Barat + 4 louver AC + tangga monyet + finial 5-tingkat puncak), `01:49` (panel relief chevron 3D putih 6-kolom + 3 tie-rod kanopi kaca), `01:52–01:58` (tangga amfiteater lobi utama + skylight 2×4 + 2 medali UNAIR + kolom kisi kayu) |

### C. Video Tier-1 Tambahan Teridentifikasi (Gagal Unduh — HTTP 403 / Verifikasi Bot YouTube)
Referensi URL valid untuk ditonton manual / sumber tambahan:
- FTMM UNAIR — *Safety Induction Airlangga Convention Center* (2025-08-05, `3:55`): https://www.youtube.com/watch?v=mgXCScgijRM
- UNAIRTV — *Alur Kendaraan dan Parkir PIMNAS 37* (2024-10-08, `3:28`): https://www.youtube.com/watch?v=iTLEvUeKVQA
- Angkasa Rahardjo — *Flying a drone morning Airlangga C* (2026-07-22, `5:00`): https://www.youtube.com/watch?v=c5F4y7ZO7w4
- Razerr Photograph — *AERIAL, KAMPUS C UNAIR* (`2:49`): https://www.youtube.com/watch?v=TSxcqkfC_eY
- UNAIRTV — *Peresmian Tujuh Gedung Baru* (2025-09-26, `2:16`): https://www.youtube.com/watch?v=edLXo0FOIJc
- UNAIRTV — *Tutup AEE 2025* (2025-02-11, `2:17`): https://www.youtube.com/watch?v=FSsivx_4E6g
- Duta UNAIR — *ACC // Unair Punya (Yasmin Elysia)* (2021-03-25, `0:52`): https://www.youtube.com/watch?v=XVhQ_QWerdk
- UNAIRTV — *Airlangga Education Expo 2026 Day 1/3* (live panjang): https://www.youtube.com/watch?v=3hsIpiMT9Zo · https://www.youtube.com/watch?v=CJLhIBDg9_k
- UNAIRTV — *Wisuda 262* (2026-06-22, `5:13`): https://www.youtube.com/watch?v=WZxzrE2aPq4
- UNAIRTV — *Pengukuhan 9.416 Maba 2026* (2026-07-31, `4:05`): https://www.youtube.com/watch?v=uhymddqXp8U
- UNAIRTV — *Plaza Airlangga Buka!* (2026-02-11, `10:46`): https://www.youtube.com/watch?v=4gpvELVOKno
- Alnachannel — *Eksplor Kampus C Motovlog 1440p* (2024-07-18, `11:47`): https://www.youtube.com/watch?v=1OGwHxxothM

### D. Dokumentasi Foto Resmi Ditsarpras UNAIR
- **Wajah Baru Gedung ACC UNAIR (Hall Bima Suci, Dewa Ruci, Bayu Tinara):** https://sarpras.unair.ac.id/news/141/show
  - Disimpan lokal: `references/acc/sarpras_photos/news141_04.jpg` (4.0 MB), `news141_05.jpg` (3.3 MB), `news141_06.jpg` (3.8 MB) — auditorium bertingkat dinding gelombang biru–kayu & panel akustik kisi kayu vertikal.
- **Serah Terima Gedung Plaza Airlangga (konteks tepat di Utara–Barat ACC):** https://sarpras.unair.ac.id/news/147/show
  - Disimpan lokal: `references/acc/sarpras_photos/news147_02.jpg`–`news147_05.jpg`.

---

## 3. Inventarisasi & Hitungan Eksak Elemen (`QA_CHECKLIST_GEDUNG.md`)

| Elemen | Jumlah / Ukuran Eksak | Sumber Verifikasi |
|---|---|---|
| Bidang atap utama (silver-blue standing seam) | **5** bidang segitiga (pentagon beraturan) | `sat_z20_acc.jpg`, `acc03 02:23` |
| Rusuk jurai / hip rib putih radial | **5** rusuk dari puncak ke 5 sudut | `sat_z20_acc.jpg`, `acc03 00:19/02:23` |
| Ornamen belah ketupat (diamond) di atap | **1** rantai keliling di tepi bawah **5** sisi + **1** cincin kerah di puncak | `roof_geometry_audit.jpg` |
| Medali bulat logo UNAIR di bidang atap | **5** (1 di tengah tiap bidang segitiga atap) | `roof_geometry_audit.jpg` (z=20 ©2026) |
| Finial / penangkal petir puncak | **1** menara kecil putih–abu bertingkat **5** ring | `vid3 01:46` (`25_...jpg`) |
| Chamfer sudut bangunan utama | **5** sudut (`~7.0–7.5 m` lebar) | `acc_osm_vertices_local_m.json` |
| **Sayap 1 — Paviliun Masuk Utama SE** | Atap miring metal abu-biru (`~20.7 × 17.7 m`) + lobi **skylight kaca 2×4 (8 panel)** (`~10.7 m`) + teras beton SW (3 payung bulat) | `sat_z20_acc.jpg`, `vid1 01:39/01:42`, `vid3 01:55` |
| **Sayap 2 — Ekspansi Timur/NE (2024)** | `36.8 × 11.3 m`, **3 bay**: atap metal Utara (`~11 m`) + **skylight grid tengah 3×4 (`~14 m`)** + atap metal Selatan (`~11 m`) | `sat_z20_acc.jpg`, `acc03 02:23` |
| **Sayap 3 — Retail & Kanopi SW** | **2** kanopi masuk persegi panjang abu-gelap + storefront `UNAIR STORE`, `BSI`, `FamilyMart` + parkir tegak lurus di depan | `sat_z20_acc.jpg`, `acc03 00:48`, `vid3 01:40` |
| **Sayap 4 — VIP Drop-off Barat/NW (MERR)** | Sayap 2 lantai (lantai 1 ACP abu, lantai 2 ACP putih + soffit kayu gelap) + panel **relief chevron 3D putih 6-kolom** + kanopi kaca **cantilever 3 tie-rod baja** + portal granit hitam otomatis (3 stiker UNAIR) + apron motif belah ketupat | `acc03 00:25/02:00`, `vid3 01:31/01:46/01:49` |
| Unit louver AC/exhaust di atap sayap Barat | **4** unit louver kotak industri berjajar + **1** tangga monyet berkandang | `vid3 01:46` (`25_...jpg`) |
| Tangga amfiteater lobi SE | **6** trap bangku kayu bertingkat di tengah, 2 handrail kaca–stainless ber-LED riser, kolom kisi kayu tinggi diapit **2** medali bulat UNAIR, atap skylight 2×4 | `vid3 01:55` (`27_...jpg`) |
| Huruf & emblem portal utama SE | Huruf timbul putih **`AIRLANGGA CONVENTION CENTER`** di atas lis fascia kanopi + **1** medali bulat perunggu UNAIR di pilar putih kiri + lampu sorot di atas fascia | `vid1 01:42` (`17_...jpg`) |

---

## 4. Konteks Bangunan Tetangga & Blind Spot

- **Plaza Airlangga (`way 684891922`):** `57.48 × 41.32 m`, center `(-268.63, 268.95)` tepat di Utara–Barat ACC (terpisah jalan drop-off). Fasad ikonik: rangka baja putih diagrid miring + menara sudut abu-arang + deretan tiang bendera sisi MERR. **Jangan digabung** ke `.glb` standalone ACC (bangun terpisah di iterasi gedung berikutnya).
- **Blind spot minor yang tersisa:**
  - Fasad ground-level sisi **Utara (belakang, `44.46 m`)** hanya tampak dari atas di `sat_z20_acc.jpg` & `acc03 02:23` (deretan pohon rindang sepanjang tepi jalan belakang — tidak ada sayap besar).
  - Fasad ground-level sisi **Timur (Ekspansi 2024 `36.8 m`)** tampak rangka atap 3-bay dari atas di `acc03 02:23` & atap selesai di `sat_z20_acc.jpg`, namun belum ada foto jalan sejajar mata dari sisi GOR.
- **Catatan integrasi Masterplan:** Placeholder lama `build_acc` di `models/build_unair_kampus_c.py:725-765` berada di `(-230.1, 196.1)` dengan `rot_z = +36°`; versi detail nanti harus memakai poligon/koordinat pentagon `way 119517918` langsung (sisi Utara sejajar Timur–Barat, bearing `89.6°`).
