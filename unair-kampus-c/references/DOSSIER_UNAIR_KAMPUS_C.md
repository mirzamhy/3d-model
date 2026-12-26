# Master Reference Dossier — UNAIR Kampus C (MERR-C, Mulyorejo, Surabaya)

Dokumen acuan produksi 3D penuh (**1 unit = 1 meter**, Z-up Blender → Y-up glTF/Three.js) untuk membangun kompleks **Universitas Airlangga Kampus C (MERR-C)** secara menyeluruh di `3d-studio-lab`.

---

## 1. Data Geografis, Origin & Skala Masterplan
* **Nama Resmi:** Kampus C Universitas Airlangga (Kampus MERR-C)
* **Alamat:** Jl. Dr. Ir. H. Soekarno (MERR), Mulyorejo, Kec. Mulyorejo, Kota Surabaya, Jawa Timur 60115
* **Origin Lokal `(0, 0)` (Pusat Poligon OSM Kampus C):**
  * `lat0 = -7.266296`, `lon0 = 112.785965`
* **Luas Poligon Kampus C (OSM):** `612.835,4 m²` (**±61,3 hektare**)
* **Dimensi Bounding Box Kampus C:** `808,8 m` (Timur–Barat, X: `-404.4 .. +404.4 m`) × `1.007,8 m` (Utara–Selatan, Y: `-503.9 .. +503.9 m`)
* **Statistik Elemen OSM (`osm_unair_c_full.json`):**
  * Total elemen OSM dalam bbox: `2.841`
  * Bangunan dalam poligon kampus (strict): `56` gedung (`431` termasuk koridor permukiman sekitar)
  * Bangunan bernama: `34` gedung
  * Badan air: `6` (termasuk **Danau Cinta UNAIR** `13.051 m²` & kolam riset FPK)
  * Area hijau/taman/lapangan: `16`
  * Area parkir: `10`
  * Gerbang/gate terpetakan: `9` titik

### Orientasi & Batas Kawasan
* **Sisi Barat (`X ≈ -380..-310 m`):** Berbatasan langsung dengan jalur protokol **Jl. Dr. Ir. H. Soekarno (MERR)** yang membentang Utara–Selatan sedikit miring ke barat daya. Ini adalah fasad depan utama kampus (deretan Plaza Airlangga, ACC, FST, FKM, Masjid Ulul 'Azmi, dan Danau Cinta).
* **Sisi Selatan (`Y ≈ -490..-420 m`):** Koridor kesehatan & ilmu hayati memanjang Barat–Timur: FKp, RSUA, ITD/LPT, RSKI, FKH, RSHP, FPK, hingga Asrama Putra.
* **Sisi Timur (`X ≈ +170..+400 m`):** Gedung Workshop, 2 tower kembar Asrama Putri (10L), Parkir Bus Flash, serta lahan terbuka hijau/ekspansi yang luas di kuadran Timur Laut (`X > 0, Y > 0`).
* **Sisi Utara (`Y ≈ +250..+500 m`):** Berbatasan dengan jalan lingkungan Mulyorejo Utara / Sutorejo.

---

## 2. Pembagian 4 Zona Produksi 3D

### Zona A — Fasad Barat-Utara & Akademik Sains-Farmasi-Teknologi
* **Airlangga Convention Center (ACC)** (`2L`, `109.0 × 95.5 m`, `6.878 m²`): Landmark oktagonal/poligonal dengan atap metal **biru-perak** khas di barat laut.
* **Plaza Airlangga** (`57.5 × 41.3 m`) & **Masjid Saifunnur** (`1L`) di utara ACC; **Universitas Terbuka Surabaya** (`1L`) di timur laut ACC.
* **GOR Kampus C** (`52.5 × 42.7 m`, `1.754 m²`): Gedung olahraga *indoor* atap lengkung/pelana metal di timur ACC, lengkap dengan Kantin GOR.
* **Fakultas Sains dan Teknologi (FST)** (`3L`, `111.7 × 134.5 m`, `9.586 m²`): Massa gedung terbesar di kampus, denah huruf E / *double-courtyard* berhalaman dalam, atap **genteng terakota** tropis.
* **Gedung Kuliah Bersama NANO / FTMM** (`10L`, `58.7 × 52.0 m`, `2.376 m²`): *High-rise* modern *smart & green building*, fasad kaca-panel putih/abu-abu, atap datar (*rooftop garden*), Auditorium Candradimuka.
* **Airlangga University Press** (`2L`, `32.0 × 51.0 m`) di antara GKB NANO dan Farmasi.
* **Fakultas Farmasi / Gedung Nanizar Zaman Joenoes (NANI)** (`10L`, `58.7 × 52.0 m`, `2.377 m²`): Gedung kembar GKB NANO (dimensi tapak & jumlah lantai identik!).
* **Fakultas Kesehatan Masyarakat (FKM)** (`3L`, `90.6 × 92.5 m`, `6.445 m²`): Denah kotak *courtyard* besar di selatan FST sepanjang MERR, atap genteng terakota.
* **Student Center** (`3L`, `60.4 × 51.7 m`, `2.261 m²`): Di timur FKM / selatan Farmasi, atap genteng terakota.

### Zona B — Jantung Ikonik (Danau Cinta, Masjid Ulul 'Azmi & Kompleks Rektorat)
* **Danau Cinta UNAIR** (`127.7 × 150.2 m`, `13.051 m²`, pusat `(-308.4, -319.3)`): Danau konservasi berbentuk dua lobus hijau gelap dengan **jembatan penghubung putih**, jalur pedestrian rindang (pohon Tabebuya), dan taman segitiga di sudut barat daya dekat MERR.
* **Masjid Ulul 'Azmi UNAIR** (`3L`, `35.8 × 37.2 m`, `874 m²`): Tepat di tepi utara-barat Danau Cinta. Gaya modern Timur Tengah, dominasi **marmer & fasad putih bersih** dengan kubah/atap putih-perak dan plaza terbuka.
* **Gedung Rektorat Universitas Airlangga** (`6L`, `78.1 × 75.1 m`, `3.240 m²`): Ikon utama Kampus C! Fasad modern **putih + aksen biru tua/navy** dengan pita kaca horizontal dan **atap limasan/joglo merah-terakota** megah di puncaknya, menghadap plaza upacara & tiang bendera ke arah Danau Cinta.
* **Gedung Kahuripan** (`3L`, `82.4 × 82.1 m`, `3.620 m²`): Denah kotak *courtyard* ber-atap genteng terakota tepat di utara-timur Rektorat.
* **Gedung Amerta** (`3L`, `40.6 × 37.9 m`), **Perpustakaan Kampus C** (`2L`, `40.1 × 33.6 m`), **Airlangga Eatery** (`1L`), dan **Airlangga Food Corner** (`3L`): Gugus layanan akademik & kuliner di timur Rektorat.
* **Lapangan Olahraga Outdoor:** 3 lapangan berwarna (basket biru-merah, futsal/tenis hijau-kuning) di sisi timur gugus Rektorat/Kahuripan.

### Zona C — Koridor Kesehatan, Riset Tropis & Ilmu Hayati (Selatan)
* **Fakultas Keperawatan (FKp)** (`3L`, `95.7 × 78.5 m`, `3.061 m²`): Kompleks *courtyard* atap terakota di utara RSUA.
* **Rumah Sakit Universitas Airlangga (RSUA)** (`7–8L`, `147.1 × 84.3 m`, `5.423 m²`): Rumah sakit pendidikan modern putih-abu bertingkat tinggi dengan atap datar & plaza depan menghadap selatan.
* **Lembaga Penyakit Tropis / ITD** (`3L`, `87.1 × 88.8 m`, `5.912 m²`): Kompleks riset *courtyard* ber-atap terakota di timur RSUA.
* **Rumah Sakit Khusus Infeksi (RSKI)** (`7L`, `128.3 × 96.8 m`, `3.522 m²`): Gedung rumah sakit modern putih-abu di sisi selatan ITD.
* **Fakultas Kedokteran Hewan (FKH)** (`3L`, `111.7 × 76.4 m`, `5.927 m²`) + **Masjid FKH** (`15.4 × 18.4 m`): Kompleks besar ber-atap genteng terakota di timur ITD/RSKI.
* **Rumah Sakit Hewan Pendidikan (RSHP)** (`3–4L`, 2 blok: `54.6 × 39.9 m` & `49.8 × 31.6 m`): Di timur FKH.
* **Fakultas Perikanan dan Kelautan (FPK)** (`3L`, `39.5 × 20.1 m`) + **Gedung C** (`9L`, `19.1 × 37.4 m`) + **Kolam Riset Akuakultur** (1 kolam `724 m²` + 3 kolam `90–120 m²`).
* **Asrama Putra** (`5L`, `34.2 × 66.5 m`, `1.446 m²`): Di sudut tenggara kampus.

### Zona D — Koridor Timur, Asrama Putri & Lahan Hijau
* **Gedung Workshop** (`1L`, `172.8 × 37.7 m`, `4.236 m²`): Dua bentang panjang beratap metal **biru cerah** membentang Barat–Timur.
* **Asrama Putri Airlangga (2 Tower Kembar)** (`10L` masing-masing, `67.7 × 19.4 m` & `67.7 × 19.2 m`, masing-masing `989 m²`): Dua menara hunian memanjang bergaya modern putih-abu atap datar di sisi timur Gedung Workshop.
* **Parkir Bus Flash** (`28.2 × 49.9 m`, `1.324 m²`) di ujung timur (`X = +374.2 m`) dan **Halte Pemberhentian Bus Flash UNAIR** di tengah kampus (`(-88.2, -10.0)`).
* **Lahan Hijau & Ekspansi Timur Laut:** Padang rumput, semak, pepohonan, dan saluran drainase alami yang luas (penting untuk *background silhouette* & *aerial realism*).

---

## 3. Tabel Metrik Gedung Utama (Koordinat Lokal Meter dari Origin)

| Gedung / Landmark | Zona | Lantai | Est. Tinggi (m) | Pusat `(X, Y)` m | Dimensi `(W × D)` m | Luas Tapak (m²) | Tipe Atap / Warna Fasad |
| :--- | :---: | :---: | :---: | :---: | :---: | ---: | :--- |
| **Fakultas Sains dan Teknologi (FST)** | A | 3 | ~13 m | `(-266.9, 37.4)` | `111.7 × 134.5` | 9.586 | Genteng terakota / putih-krem |
| **Airlangga Convention Center (ACC)** | A | 2 | ~16 m | `(-236.0, 192.2)` | `109.0 × 95.5` | 6.879 | Metal poligonal biru-perak / kaca |
| **Fakultas Kesehatan Masyarakat (FKM)** | A | 3 | ~13 m | `(-288.9, -121.7)` | `90.6 × 92.5` | 6.445 | Genteng terakota / putih-krem |
| **Fakultas Kedokteran Hewan (FKH)** | C | 3 | ~13 m | `(167.2, -412.0)` | `111.7 × 76.4` | 5.927 | Genteng terakota / putih-krem |
| **Lembaga Penyakit Tropis (ITD)** | C | 3 | ~14 m | `(20.3, -383.1)` | `87.1 × 88.8` | 5.912 | Genteng terakota / putih |
| **RS Universitas Airlangga (RSUA)** | C | 7–8 | ~32 m | `(-108.8, -382.3)` | `147.1 × 84.3` | 5.423 | Atap datar / putih-abu modern |
| **Gedung Workshop** | D | 1 | ~8 m | `(27.3, -37.7)` | `172.8 × 37.7` | 4.236 | Pelana metal biru cerah |
| **Gedung Kahuripan** | B | 3 | ~14 m | `(-118.6, -181.2)` | `82.4 × 82.1` | 3.620 | Genteng terakota / putih-krem |
| **RS Khusus Infeksi (RSKI)** | C | 7 | ~28 m | `(39.9, -404.4)` | `128.3 × 96.8` | 3.522 | Atap datar / putih-abu modern |
| **Gedung Rektorat UNAIR** | B | 6 | ~30 m | `(-194.1, -236.1)` | `78.1 × 75.1` | 3.240 | Limasan/joglo merah-terakota / putih-navy |
| **Fakultas Keperawatan (FKp)** | C | 3 | ~13 m | `(-104.0, -352.0)` | `95.7 × 78.5` | 3.061 | Genteng terakota / putih-krem |
| **Fakultas Farmasi (Gedung NANI)** | A | 10 | ~40 m | `(-142.7, -44.4)` | `58.7 × 52.0` | 2.377 | Atap datar / kaca-panel putih-abu |
| **GKB NANO (FTMM)** | A | 10 | ~40 m | `(-117.9, 77.1)` | `58.7 × 52.0` | 2.376 | Atap datar + rooftop garden / kaca-putih |
| **Student Center** | A | 3 | ~13 m | `(-146.7, -114.5)` | `60.4 × 51.7` | 2.261 | Genteng terakota / putih |
| **GOR Kampus C** | A | 2 | ~14 m | `(-120.6, 135.5)` | `52.5 × 42.7` | 1.754 | Atap lengkung/pelana merah-metal |
| **Plaza Airlangga** | A | 1–2 | ~9 m | `(-268.6, 268.9)` | `57.5 × 41.3` | 1.746 | Modern putih-kaca |
| **Asrama Putra** | C | 5 | ~18 m | `(348.0, -458.6)` | `34.2 × 66.5` | 1.446 | Atap datar / terakota-putih |
| **RSHP (2 Blok)** | C | 3–4 | ~15 m | `(245, -437)` | `54.6 × 39.9` + `49.8 × 31.6` | 2.515 | Genteng terakota / putih |
| **Airlangga University Press** | A | 2 | ~9 m | `(-127.4, 6.1)` | `32.0 × 51.0` | 1.198 | Genteng terakota / putih |
| **Asrama Putri Airlangga (2 Tower)** | D | 10 | ~36 m | `(205.7, -62.0)` & `(301.6, -56.9)` | `67.7 × 19.3` (×2) | 1.978 | Atap datar / modern putih-abu |
| **Airlangga Food Corner** | B | 3 | ~12 m | `(-29.8, -264.6)` | `39.8 × 31.0` | 938 | Genteng terakota / putih |
| **Masjid Ulul 'Azmi UNAIR** | B | 3 | ~18 m | `(-312.9, -206.0)` | `35.8 × 37.2` | 874 | Kubah putih-perak / marmer putih |
| **Gedung Amerta** | B | 3 | ~13 m | `(-158.2, -208.2)` | `40.6 × 37.9` | 764 | Genteng terakota / putih |
| **Perpustakaan Kampus C** | B | 2 | ~10 m | `(-72.7, -218.9)` | `40.1 × 33.6` | 697 | Genteng terakota / putih |
| **Fakultas Perikanan & Kelautan (FPK)** | C | 3 | ~13 m | `(303.3, -420.9)` | `39.5 × 20.1` | 532 | Genteng terakota / putih |
| **Gedung C (dekat FPK/Asrama)** | C | 9 | ~32 m | `(326.0, -454.2)` | `19.1 × 37.4` | 491 | Modern putih-abu |
| **Danau Cinta UNAIR** | B | — | `Z = -0.5 m` | `(-308.4, -319.3)` | `127.7 × 150.2` | 13.051 | Air hijau gelap + jembatan putih |

---

## 4. Aset Referensi Tersedia di Folder Ini

> Citra satelit, foto, dan lembar kontak hanya tersimpan di laptop, tidak ikut di repositori. Sumbernya ada di `THIRD_PARTY_NOTICES.md`.

* **Data Vektor OSM Mentah:** [osm_unair_c_full.json](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/osm_unair_c_full.json) (2.841 elemen geometri mentah, siap diekstrusi langsung di Blender/Three.js)
* **Metrik Terstruktur:** [unair_c_metrics.json](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_metrics.json) (koordinat lokal meter, dimensi, luas, tingkat lantai, gerbang, POI)
* **Blueprint CAD Metrik (2000×1600):** [unair_c_blueprint.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_blueprint.png)
* **Ortofoto Satelit Esri Overview (z=16):** [sat_unair_c_overview.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/sat_unair_c_overview.jpg)
* **Ortofoto Satelit 4 Zona Detail (z=18, ~0.6 m/px):** [sat_unair_c_zones.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/sat_unair_c_zones.jpg) + folder `satellite/`
* **Lembar Kontak Foto Wikimedia Commons:** [unair_c_photos_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_photos_sheet.png) + `photos/credits.json` *(Catatan hasil audit visual: foto `[09]` adalah Gedung Rektorat Kampus C dan `[04]` adalah RSUA Kampus C; foto `[01–03, 05–08]` berasal dari Kampus B/Museum Etnografi sehingga perlu dilengkapi foto lapangan/Street View tambahan untuk fasad Masjid Ulul 'Azmi, ACC, dan GKB NANO jika ingin detail hero ekstrem)*
* **Lembar Kontak Google Street View (12 Sudut Hero, 2024–2026):** [unair_c_streetview_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_streetview_sheet.png) + folder `streetview/` (`sv01`–`sv12` ukuran 1200×800 bebas UI)
* **Satelit Google Maps Terbaru (©2026 Airbus/Maxar):** [01_gmaps_sat_2026_overview.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/streetview/01_gmaps_sat_2026_overview.png)
* **Skrip Reproducible:**
  * [fetch_osm_unair_c.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/fetch_osm_unair_c.py)
  * [fetch_unair_c_satellite.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/fetch_unair_c_satellite.py)
  * [fetch_unair_c_photos.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/fetch_unair_c_photos.py)
  * [save_streetview_sheet.py](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/save_streetview_sheet.py)

---

## 5. Hasil Audit Google Maps 2026 & Google Street View (Detail Aktual untuk Material & Modeling)
Temuan visual langsung dari tangkapan Google Street View (Mei 2024 – Jan 2026) dan citra satelit Google 2026:
* **Gedung Rektorat (6L):** Atap limasan/joglo **cokelat tua-abu** bertingkat (bukan merah terang), fasad krem-putih dengan kolom marun/cokelat tua, kisi geometris biru-putih-hitam + teks `UNIVERSITAS AIRLANGGA` di lantai atas, portico drop-off limasan, plaza ubin krem berornamen kompas + paving belah ketupat abu-krem.
* **Danau Cinta:** Tepi beton rapi + **railing pagar hitam horizontal 3-palang**, trotoar putih tepi air, dan jembatan pedestrian lurus ramping.
* **Masjid Ulul 'Azmi (3L):** Massa melengkung/silindris putih bersih dengan **fasad kisi-kisi ornamen Islami (*mashrabiya*)**, tangga luar lebar langsung ke lantai 2, dan menara kotak putih.
* **Gerbang Utama Kampus C:** **Pilar silindris biru cerah UNAIR**, dinding krem-kuning pucat, arch lengkung klasik, atap genteng cokelat, **relief Garuda Mukti** di atas pos satpam, dan deretan bendera fakultas warna-warni.
* **GKB NANO (FTMM 10L) & Farmasi NANI (10L):** Menara kembar **putih + aksen biru UNAIR + abu-abu + curtain wall kaca gelap**, lengkap dengan kanopi selasar pejalan kaki & median taman berkanstin **kuning-biru** khas UNAIR.
* **FST (3L):** Fasad krem-putih + aksen biru tua & kuning UNAIR, atap genteng terakota, koridor paving.
* **RSUA (7–8L):** Fasad rumah sakit putih–abu-abu dengan aksen biru & merah + papan nama besar `RUMAH SAKIT UNIVERSITAS AIRLANGGA` di puncak.
* **Update Terbaru Satelit 2026:** Gedung Workshop di sisi timur kini sudah berubah dari 2 blok atap biru menjadi bangunan memanjang abu-abu modern; area **Lapangan Futsal Outdoor Kampus C** dan **Rumah Kompos** juga sudah terbangun rapi.

---

## 6. Hasil Bedah 3 Video Referensi YouTube (Khusus Kampus C, 2024–Des 2025)
Sumber tersimpan di [unair-kampus-c/references/videos](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos) (`vid1_Zc7G8SoOGIs.mp4` Des 2024, `vid2_cblHfS3iz00.mp4` Jan 2025 *hanya segmen 00:00–03:20 Kampus C*, `vid3_BECoy7Vs0Ys.mp4` Des 2025) + lembar kontak [vid1_part1_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos/vid1_part1_sheet.jpg), [vid1_part2_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos/vid1_part2_sheet.jpg), dan [vid3_keyframes_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/videos/vid3_keyframes_sheet.jpg):

* **Plaza Patung Garuda Mukti & Taman Depan MERR (`vid1 00:36`, `vid3 06:26–06:53`):**
  * Pedestal krem besar bertuliskan **`UNIVERSITAS AIRLANGGA / KAMPUS MERR-C / SURABAYA - INDONESIA`**, di atasnya **Patung Batu Garuda Mukti** megah, dengan latar belakang **~16 tiang bendera fakultas warna-warni**.
  * Di sekitarnya terdapat taman pelataran modern: hamparan **rumput sintetis hijau**, bangku kayu panjang, paving garis geometris, dan **dinding bata ekspos merah** bertuliskan **`UNAIR #287`** (update QS WUR 2026 di Des 2025; sebelumnya `#308` di Des 2024).
* **Danau Cinta & Jembatan Bata Merah (`vid1 00:48`, `vid2 00:53–01:13`, `vid3 05:26–06:20`):**
  * Memiliki **jembatan 3-lengkung bata merah** berpagar besi melengkung (bukan hanya jembatan lurus), **air mancur/aerator** di tengah danau, ikan koi oranye, **bangku besi tempa hitam bermotif bunga putih**, **tugu 3D `#287`** di tepi pagar hitam, serta **terowongan pergola tanaman rambat hijau** menuju Plaza Garuda Mukti.
* **Gedung Kembar GKB NANO (FTMM) & Gedung NANI (Farmasi) — 10 Lantai (`vid1 01:48, 02:00, 09:12, 09:48`, `vid3 02:20–03:40`):**
  * **Puncak atap sangat ikonik:** bermahkota **piramida skylight kaca/rangka metal abu-abu gelap** di tengah atap datar!
  * Fasad putih + pita kaca gelap per lantai + **2 kolom vertikal biru UNAIR lebar** + teks **`NANO`** / **`NANI`** + emblem UNAIR di puncak.
  * Depan GKB NANO terdapat **monumen patung molekul fullerene (*buckyball* metalik silver)** di atas pedestal krem + kanopi drop-off hitam-abu.
  * Depan Gedung NANI terdapat papan beton abu-abu besar **`GEDUNG NANI / FAKULTAS FARMASI`** + pilar putih beremblem UNAIR + panel **`LABORATORIUM MULTI-PURPOSE / PUI-PT SCT / AHPC`**.
* **Airlangga Convention Center / ACC (`vid1 01:36, 03:48–04:12`, `vid3 01:26–01:53`):**
  * Portal beton miring abu-abu bertuliskan **`AIRLANGGA CONVENTION CENTER`**, fasad panel relief geometris putih chevron/zig-zag, rangka segitiga kaca di koridor, lobi skylight kaca + kisi kayu vertikal, hall kapasitas **±7.000 orang** berkursi **kuning-biru UNAIR**, plus **UNAIR Store, FamilyMart, dan BSI** di area dasar.
* **GOR Kampus C & Kantin GOR (`vid1 01:24`, `vid3 02:00–02:13`):**
  * GOR berdinding **panel bergelombang biru UNAIR**, atap pelana putih dengan emblem bulat UNAIR besar di tengah fasad segitiga. Kantin GOR semi-terbuka berangka baja putih + tenda UNAIR biru-putih.
* **Jalan Boulevard / "Malioboro" Kampus C (`vid1 12:24`, `vid2 01:20–01:53`, `vid3 03:00–03:46`):**
  * Koridor pedestrian lebar berpaving **pola kotak/papan catur krem-abu**, **lampu taman klasik tiang hijau-tua/hitam berkepala 2 bola putih** beralas batu alam, **gazebo kayu beratap genteng terakota**, dan selasar kanopi metal abu-abu berpilar batu alam hitam-putih.
* **Airlangga Eatery (`vid2 02:40–03:13`):**
  * Eksterior **kanopi atap gelap datar/miring berlubang lampu linear**, ditopang **pilar bundel cokelat-terakota**, dengan huruf timbul putih besar **`Airlangga Eatery`** di atas planter batu abu-abu. Interior berpilar kuning-oranye cerah.
* **Student Center (`vid1 13:00`), FKp (`vid1 12:12`), FKH (`vid1 10:24`), FPK (`vid1 11:12–12:00`), FST & FKM (`vid3 03:53–04:46`):**
  * **Student Center:** 3 lantai, atap limasan terakota, **dinding bata ekspos merah-cokelat** + teks timbul `STUDENT CENTER`.
  * **FKp:** 3 lantai, atap joglo/limasan terakota, pedimen segitiga krem beremblem Garuda Mukti, aksen biru tua.
  * **FKH:** portico beratap limasan terakota + pilar biru tua.
  * **FPK:** kompleks **kolam riset akuakultur beratap kanopi polikarbonat biru** + papan nama putih-biru.
  * **FST & FKM:** FST punya totem biru tinggi `"The Best Science With Morality"` + kolom silinder abu-abu; FKM punya taman depan asri + papan nama hitam.
* **Lapangan Olahraga Outdoor (`vid1 13:12`):** Pagar kawat tinggi hitam, lantai lapangan **biru + area kunci oranye-terakota**, gazebo atap lengkung putih.
* **Props Mobilitas Ikonik:** **Bus Flash UNAIR** (biru tua + grafis kuning *"Excellence With Morality"*) & **UNAIR Bike** (sepeda listrik kuning-krem keranjang hitam berkode `C xxx` dengan stasiun parkir berkanopi lengkung).

---

## 7. Detail Arsitektur Tambahan dari 10 Tangkapan Street View Close-Up (User)
Diarsipkan di [unair-kampus-c/references/user_streetview](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/user_streetview) + lembar kontak [unair_c_user_refs_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_user_refs_sheet.png):

* **Signature Bahasa Arsitektur Gedung 2–3 Lantai Kampus C (`u06`, `u07`, `u08`):** Hampir seluruh kompleks 2–3 lantai (Kahuripan, AUP, Student Center, FKp, FKH) memakai kombinasi khas **dinding putih/abu muda + genteng terakota oranye + LISTPLANG/TRITISAN BIRU TUA (`#1E3A8A`)** di tepi atap setiap lantai!
* **Institute of Tropical Disease / ITD (`u10`):** **Bukan gedung kotak biasa!** Fasad depannya **MELENGKUNG (curved facade)** 3 lantai berwarna putih-abu dengan pola **roster/kisi beton kotak-kotak**, **pedimen segitiga berlis merah-terakota & latar toska** bertuliskan `INSTITUTE OF TROPICAL DISEASE` + emblem UNAIR, **piramida kaca biru-gelap** di puncak atap, dan bundaran taman + 3 tiang bendera di depan.
* **GOR Kampus C / Sayap ACC (`u04`) & Kantin GOR (`u03`):** Gedung samping GKB NANO punya **fasad panel putih-abu dengan mahkota fascia miring KUNING-EMAS mencolok** + kanopi pintu biru; di sebelahnya **Kantin GOR** 2 lantai atap pelana putih dengan spanduk merah dan lapangan paving terbuka luas.
* **Student Center Close-Up (`u08`):** 3 lantai dengan sabuk atap genteng terakota + listplang biru tua di tiap lantai, portico limasan terakota di depan, dan risalit tengah putih-abu bertuliskan huruf timbul **`STUDENT CENTER`** emas/oranye.
* **Asrama Putra (5L) + Gedung C (9L) + FPK (`u01`) & FKH/RSHP (`u02`):**
  * **Asrama Putra (5L):** Fasad krem-kuning pucat, atap genteng terakota, menara antena di atap.
  * **Gedung C (9L):** Menara putih-abu modern dengan **tangga darurat eksterior putih terbuka** dan **garis aksen merah vertikal**.
  * **FKH/RSHP:** Kombinasi putih + dinding oranye-terakota + **dinding roster/kerawang beton abu-abu** di lantai dasar.
* **Sayap Gedung Grid Biru (5–6L) + Pendopo Terakota (`u09`):** Gedung vertikal ramping dengan **grid kolom-balok biru tua** di atas dinding putih, atap pelana metal lebar, dan pendopo besar beratap limasan terakota berpilar abu-biru.
* **Boulevard & Median (`u05`):** Median taman berpola **belah ketupat rumput hijau + paving putih**, rambu panah biru `KELUAR`, dan *zebra cross* lebar menuju kompleks GKB NANO & NANI.
* **RSUA, RSKI & FKp — Koridor Selatan (`u11`–`u15`, lembar [unair_c_user_refs_part2_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/unair-kampus-c/references/unair_c_user_refs_part2_sheet.png)):**
  * **RSUA (`u11`, `u12`, `u14`):** Fasad modern **panel ACP abu-abu perak kotak-kotak** dengan jendela persegi seragam, pita kaca lantai 2, serta **blok aksen MERAH-MARUN besar** di sisi selatan & pita kaca biru-merah di lantai teratas; dipagari **pagar besi biru bertiang beton krem-merah** sepanjang Jl. Dharmahusada Permai.
  * **FKp (`u13`):** Atap joglo/limasan terakota bertingkat berpuncak runcing di tengah, portico abu-putih, monumen papan nama beton `FAKULTAS KEPERAWATAN` di taman bundar kecil, dan trotoar pola 3-kotak miring.
  * **Koridor Selatan Satelit 2026 (`u15`):** Memastikan sambungan massa **RSUA + FKp ↔ ITD (melengkung) + ICU RSKI ↔ FKH ↔ RSHP ↔ FPK + Gedung C (9L) + Asrama Putra (5L)**.

---

## 8. Rekomendasi Rencana Pembangunan 3D Penuh (`3d-studio-lab` Pipeline)
Mengacu pada `AGENTS.md` (Pipeline #2 Environment + #4 Real-World 3D City):
1. **Tahap 1 — Base Terrain, Road Network & Water (`Z = 0.000 m`):**
   * Ekstrak langsung jalan MERR, jaringan jalan internal kampus, trotoar, area parkir, poligon **Danau Cinta** (`Z = -0.5 m` dengan permukaan air reflektif + jembatan putih), dan kolam riset FPK dari `osm_unair_c_full.json`.
2. **Tahap 2 — Hero Landmark Buildings (Detail Arsitektural Tinggi):**
   * Prioritaskan 6 bangunan hero: **Gedung Rektorat (6L + atap joglo merah)**, **Masjid Ulul 'Azmi (3L + kubah putih)**, **GKB NANO & Farmasi NANI (kembar 10L kaca modern)**, **ACC (atap oktagonal biru-perak)**, dan **RSUA (7–8L modern)**.
3. **Tahap 3 — Faculty & Campus Massing (Prosedural Berbasis Footprint OSM):**
   * Ekstrusi otomatis seluruh 56 gedung dalam poligon kampus memakai footprint nyata OSM + generator atap *courtyard* genteng terakota (FST, FKM, Kahuripan, FKp, ITD, FKH, FPK, Student Center) vs atap datar/metal (RSKI, Asrama Putri 10L, Gedung Workshop biru, GOR).
4. **Tahap 4 — Props, Vegetasi & Konteks Sekitar:**
   * Pohon peneduh & Tabebuya di sekitar Danau Cinta dan MERR, lapangan basket/tenis outdoor, tiang bendera plaza Rektorat, Bus Flash UNAIR, lampu jalan, serta blok permukiman Mulyorejo LOD rendah sebagai *background framing*.
5. **Tahap 5 — Verifikasi & Output:**
   * Jalankan `tools/inspect_glb.py --all-passes` (Wireframe, Clay/AO, Direct PBR, Beauty) untuk setiap aset hero, lalu rakit di **Three.js r178** (kamera preset `[1]`–`[8]`, mode Walk/Fly `WASD`, dan `window.seek(t)` untuk video reel sinematik).
