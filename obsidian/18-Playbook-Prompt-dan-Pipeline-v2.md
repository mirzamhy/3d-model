---
title: Playbook Prompt Engineering & Pipeline 3D v2 (Class-A Car, 4-Layer Scene & Dual-Mode OSM City)
tags: [playbook, sop, pipeline, prompt, modeling, gis, threejs]
created: 2026-12-24
---

# 18 — Playbook Prompt Engineering & Pipeline 3D v2

Playbook operasional hasil sintesis 5 studi kasus video di [[17-Bedah-5-Video-Referensi-3D-AI]]. Gunakan ini bersama [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]], [AGENTS.md](file:///C:/Mirza%20Personal/3d-studio-lab/AGENTS.md), dan [SKILL.md](file:///C:/Mirza%20Personal/3d-studio-lab/.claude/skills/3d-studio-pipeline/SKILL.md).

Kembali ke [[Home]] · Audit referensi: [[16-Papan-Referensi]]

---

## Playbook A — Pipeline Hard-Surface / Otomotif Class-A (8 Tahap)

> [!CAUTION] Anti-Pattern yang Dilarang untuk Mobil Hero
> Jangan pernah membuat *monolithic loft* 45k vertex lalu memotongnya dengan *Boolean* destruktif (gaya Opus 5.5 / `build_r34.py` lama). Hasilnya: bahu lembek, normal terjepit di sekitar *wheel arch*/lampu, dan tidak ada *shut line* nyata.

### Alur Kerja 8 Tahap
1. **Measure (Kalibrasi 3D):** Pakai PnP camera match (pola `models/rb20/build_rb20.py`) atau foto ortografis terukur → kunci tabel landmark `(x, y, z)` meter (wheelbase, track width, tinggi atap, pusat as roda, garis bahu).
2. **Feature Curves:** Tarik kurva Bézier/spline 3D mulus lewat landmark utama (*roofline*, *beltline*, *hood crown*, *fender ridge*, *rocker sill*, *arch profile*).
3. **Low-Poly All-Quad Control Cage:** Jahit kurva menjadi *control cage* jarang (ratusan quad) dengan *edge loop* konsentris di *wheel arch* & aliran bahu longitudinal menerus.
4. **SubD + Zebra Continuity Gate:** Terapkan `SUBSURF` level 2–3 lalu jalankan **`tools/inspect_glb.py --zebra`** pada *master skin* utuh **sebelum** memotong apa pun. Revisi sampai pita refleksi mulus tanpa patah/*pinch*.
5. **Guide-Preserving Panel Split:** Potong *master skin* sepanjang *shut line* asli (kap, fender, bumper, pintu, atap, *quarter panel*, *decklid*). Gunakan `Shrinkwrap` / `Data Transfer` normal dari *master guide* + `Solidify` (bibir dalam gelap) + `Bevel` (`0.5–1.5 mm`, celah fisik `1.5–3 mm`).
6. **Hollow Cut-Through Vents & Internals:** Potong bukaan nyata untuk louver, NACA duct, dan grille heksagonal. Selalu bangun rongga gelap + komponen mekanis di baliknya (sirip radiator, manifold/pipa knalpot, heat shield, lantai sasis, kabin).
7. **Modular Sub-Assembly Collections:** Pisahkan pivot & koleksi untuk `Chassis/Cabin`, `Wheels/Brakes` (`Wheel_*` terpisah dari `Brake_Calipers` diam), `Lamps` (housing + reflektor/LED + lensa bening), `Aero/Actuators`, dan `Badges/Hardware`.
8. **Calibrated PBR & Softbox Cyclorama:** Pasang shader PBR terkalibrasi (tabel di bawah) + *area light* softbox besar di atas cyclorama gelap agar highlight mengalir seperti pita kontinu.

### Resep Socket Principled BSDF (Blender 5.2)

| Material | Parameter Inti | Catatan |
| :--- | :--- | :--- |
| **Cat Metalik Clearcoat** | `Metallic: 0.0–0.85`, `Roughness: 0.15–0.35`, `Coat Weight: 1.0`, `Coat Roughness: 0.02–0.05` | Pita highlight softbox harus tajam & halus. |
| **Karbon 2×2 Twill** | Peta normal + roughness anyaman **searah UV**, `Roughness: 0.18–0.30`, `Coat Weight: 1.0`, `Coat Roughness: 0.03–0.08`, `IOR: 1.5` | Jangan pernah pakai abu-abu matte polos. |
| **Lensa Lampu / Polikarbonat** | `Transmission`/`Alpha`, `Roughness: 0.02–0.05`, `IOR: 1.49–1.52`, `Coat Weight: 1.0` | Wajib menutupi proyektor, DRL & bezel 3D di dalamnya. |
| **Rotor Keramik Bor** | `Metallic: 0.25–0.55`, `Roughness: 0.35–0.50` + peta aus radial & lubang bor | Lengkapi *hat* berbaut & kaliper 3D bermerek. |
| **Sidewall Ban Satin** | Base gelap `~0.03–0.05`, `Roughness: 0.55–0.72`, `Bump` tipis untuk teks timbul | Hindari teks stiker putih datar untuk spek showroom. |

### Roadmap Upgrade `Skyline R34 v6` (`models/skyline_r34/`)
1. Lengkapi minimal 4 foto referensi di [[Ref-Skyline-R34]] (samping, depan, belakang, 3/4) + PnP/blueprint overlay.
2. Ganti *single deformed cube cage* dengan *feature curves* → *sparse quad cage* (kap, bahu khas R34, pilar C, fender melebar).
3. Verifikasi **Zebra Pass** (`inspect_glb.py --zebra`) sebelum memotong celah panel pintu/kap/bumper/bagasi.
4. Potong bukaan *intercooler*, *hood vent*, *brake duct*, dan rumah lampu depan/belakang (lensa bening + reflektor bulat ikonik R34).
5. Bangun ulang velg TE37/OEM + rotor bor + kaliper Brembo + karbon diffuser/wing ber-clearcoat.

---

## Playbook B — Template Prompt 4-Lapis Lingkungan Sinematik & QA 5-Pass

Gunakan struktur ini setiap kali membuat brief adegan naratif/lingkungan Blender (pelajaran langsung dari Video 2 Desert Nomad):

```text
[SUBJECT & HERO GEAR]
- Subjek: <deskripsi siluet multi-part, bukan manekin primitif>
- Perlengkapan & material: <ransel/tali/pakaian bertekstur aus, berat pose/aksi>
- Kain/gerak sekunder: <quad cloth sim resolusi tinggi, tepi robek/fray, medan angin bersama>

[LAYER 1 — FOREGROUND (FG)]
- Micro-displacement tanah: <riak pasir / retak aspal / batu pecah nyata>
- Prop pembingkai kamera: <tiang, bendera, drum/puing terkubur, kabel, vegetasi>

[LAYER 2 — MIDGROUND (MG)]
- Anchor naratif / kitbash massing: <bangkai kendaraan/struktur, viaduct, menara, bangunan kunci>

[LAYER 3 — BACKGROUND (BG)]
- Siluet monumental: <benteng/skyline/pegunungan yang dipisahkan kabut aerial perspective>

[LAYER 4 — LIGHTING, ATMOSPHERE & COLOR]
- Arah cahaya utama: <sudut rendah backlight/contre-jour untuk rim light dramatis>
- Atmosfer: <heterogeneous volumetric haze + partikel/plume debu/hujan/asap>
- Palet & grading: <palet terbatas natural, AgX, bloom/glare terkendali>

[CAMERA & TECHNICAL]
- Lensa & jarak: <mis. 35 mm / 50 mm, tinggi mata, komposisi rule-of-thirds>
- Target pass QA: Wireframe -> Clay/AO -> Direct PBR (tanpa fog) -> Final Volumetric

[NEGATIVE CONSTRAINTS]
- Tanpa bukit Perlin licin kosong, tanpa manekin primitif polos, tanpa bayangan tinggi datar,
  tanpa warna plastik jenuh, dan jangan gunakan kabut tebal untuk menyembunyikan geometri buruk.
```

### Protokol QA 5-Pass Wajib
1. **Wireframe-on-Shaded:** cek kepadatan *quad* terrain/kain & pastikan tidak ada *ngon soup* hasil Boolean.
2. **Clay + AO/Cavity:** cek siluet, kepadatan prop FG/MG/BG, *bevel* panel, dan *micro-displacement* tanpa bantuan tekstur/kabut.
3. **Zebra Reflection** *(khusus hard-surface)*: cek kontinuitas G2/G3 sebelum potong panel.
4. **Direct PBR (Tanpa Volumetrik):** pastikan nilai *albedo*, *roughness*, dan *clearcoat* terbaca benar.
5. **Volumetric Beauty + AgX Glare:** poles kabut, partikel debu/hujan, dan kontras rim light.

---

## Playbook C — Audit Hyper-Detail & Loop Per Sub-Assembly (7 Standar Mikro)

Telemetri Video 3 (`Opus 5.6 MAX` memakai **20.2× token** dan **16.0× waktu** dibanding `6.3 Astra ULTRA`) membuktikan bahwa lompatan kualitas foto studio datang dari **iterasi mikro per bagian**, bukan satu skrip raksasa sekali jalan.

### Pecah QA Hero Car Menjadi 6 Loop Close-Up Independen
1. `headlamp_closeup` — lensa luar bening, LED DRL, proyektor, bezel karbon, celah kap/fender.
2. `wheel_brake_closeup` — anyaman karbon velg, center-lock, sidewall timbul, rotor bor, kaliper 3D.
3. `louver_intake_closeup` — bilah louver bebas berdiri (bukan benjolan solid) + rongga ducting + intake samping.
4. `rear_mesh_exhaust_closeup` — mesh heksagonal terbuka + manifold/pipa di baliknya + plat + diffuser.
5. `roof_cabin_glass_closeup` — karbon *clearcoat* atap/scoop + interior kabin/engine bay terlihat di balik kaca.
6. `softbox_turntable` — alur highlight pita kontinu di seluruh panel dari depan 3/4, samping, dan belakang 3/4.

### Rubrik Pass/Fail 7 Poin (Biner Ya/Tidak)
- [ ] Semua ventilasi, louver, dan grille benar-benar berlubang dengan komponen/rongga gelap di baliknya?
- [ ] Semua *shut line* memiliki celah fisik + *return lip* gelap + bevel penangkap kilau?
- [ ] Serat karbon menggunakan anyaman 2×2 twill searah UV ber-clearcoat (`Coat Weight = 1.0`)?
- [ ] Lampu, kaca kabin, dan kaca mesin memiliki lapisan optik bening membungkus interior 3D nyata?
- [ ] Roda, rem, baut, dan aktuator sayap memiliki detail 3D (bukan tekstur datar)?
- [ ] Pita pantulan Zebra & softbox mengalir mulus melintasi batas antar panel?
- [ ] Tidak ada artefak *clipping*, teks terbalik/UV mirror (seperti `LAUNDRY` di Video 4), atau objek melayang?

---

## Playbook D — Arsitektur Dual-Mode 3D City Engine (`OSM + NASA DEM + ESRI + Three.js`)

Gabungan terbaik dari **Video 4 (Jakarta cinematic shader & Remotion)** + **Video 5 (Rome/Florence walkable tiled city)**:

### 1. Prep Data Offline (Berparameter `lat0, lon0`)
Cukup ganti 2 angka `(lat0, lon0)` untuk pindah kota (mis. Jakarta Bundaran HI `-6.1950, 106.8230` ↔ Surabaya ↔ Roma ↔ Florence):
- **Elevasi:** NASA DEM → mesh terrain nyata.
- **Vektor OSM (Overpass / Geofabrik `.pbf`):** `buildings`, `highway` (plus `layer=1` untuk flyover/Semanggi), `railway=subway`, `waterway`, `leisure=park`.
- **Proyeksi Metrik Lokal + Invers DMS:**
  - `x = (lon - lon0) * 111320 * cos(lat0)`
  - `z = -(lat - lat0) * 110540`
  - Gunakan inversnya untuk readout `WGS84 DMS` real-time di HUD.
- **Interpolasi Tinggi Tetangga (~90% OSM kosong):** pakai k-NN / *inverse-distance weighting* (IDW) dari gedung bertag `height`/`building:levels` terdekat (fallback district-aware jika seluruh blok kosong).
- **Deteksi Pohon Otomatis (ESRI World Imagery):** segmentasi warna/NDVI piksel kanopi hijau → titik `(x, z)` untuk `InstancedMesh` pohon 3D.
- **Zona Detail Hero (`~1.5 km`):** hanya bangun atap miring, jendela cekung ber-shutter, balkon, lampu jalan, dan landmark khusus di koridor kamera/hero; biarkan luar radius tetap ringan.

### 2. Batching Real-Time & Unified GLSL City Shader (48k+ Bangunan @ 60 FPS)
- **Jangan** buat 48.000 objek `THREE.Mesh` terpisah! Potong kota menjadi tile **`1 km × 1 km`** dan gabungkan poligon dinding + atap (*Earcut*) menjadi **1–2 `BufferGeometry` per tile** (~25 draw call total).
- Atribut vertex wajib per bangunan: `aHeight`, `aBuildingCenter (vec2)`, `aSeed`, `aDistrictId`.
- Satu material GLSL (`onBeforeCompile` / `ShaderMaterial`) menggerakkan seluruh mode visual via uniform:
  - `uRevealRadius` + `uRevealCenter` → gelombang materialisasi oranye (Bundaran HI).
  - `uScanY` + `uXrayMix` → *floor-slice X-Ray* cyan (`fract(y / 3.8)` + garis vertikal mullion).
  - `uThermalMix` → gedung ungu-hitam + edge lavender & peta kontur ketinggian thermal `DataTexture` (Melawai).
  - `uBlackoutRadius` + `uEmissivePower` → pemadaman listrik berantai radial (Kota Tua).
- **Efek Sekunder Hemat GPU:**
  - Lampu lalu lintas & *beacon* merah atap (`>60 m`) → `InstancedMesh` dari spline LUT `DataTexture`.
  - Hujan `9,000` drop → kotak toroidal mengelilingi kamera dengan uniform **`uTimeScale`** (`0.0` = `TIME STOPPED`).
  - Refleksi basah → half-res planar `Reflector` **hanya aktif di plaza hero aktif** berdasarkan jarak kamera.
  - Terowongan MRT 3-tahap → 1 `TubeGeometry` dengan atribut `vTunnelProgress` (beton → rusuk TBM oker → wireframe CAD emas).

### 3. Runtime Dual-Mode
1. **Explorer Interaktif (Gaya Video 5+):**
   - 3-tier distance LOD (`Near: full detail` / `Farther: simpler` / `Far: simplest`).
   - *Dynamic resolution scaling* (`0.5–1.0` DPR otomatis menjaga FPS).
   - Kontrol `WASD` **Fly & Walk**, toggle waktu (Siang / Golden Hour / Rainy Noir / Blackout), toggle shader lens (Standard / Thermal / X-Ray / Radar), klik gedung untuk info OSM, serta preset kamera **`[1]`–`[8]`** & Tour **`[T]`**.
2. **Director / Video Mode (Gaya Video 4 + `3d-studio-lab`):**
   - `CatmullRomCurve3` kamera + timeline JSON menggerakkan uniform shader & HUD georeferensi (`ALT`/`DEPTH`, kompas, `SEARCH AREAS`, `RX` subtitle).
   - Hook deterministik `window.seek(t)` → CDP/FFmpeg (`yuv420p`, `tv`, `bt709`, `48 kHz` audio).
