---
title: Bedah Detail 5 Video Referensi 3D AI (Modeling, Prompting, Kota OSM & Walkable City)
tags: [riset, bedah-video, pipeline, modeling, gis, prompting]
created: 2026-12-24
---

# 17 — Bedah Detail 5 Video Referensi 3D AI

Catatan ini mendokumentasikan hasil **bedah frame-by-frame (swarm 4 analis)** terhadap 5 video referensi 3D berbasis AI untuk meningkatkan kualitas pemodelan, prompt engineering, audit mikro-detail, serta arsitektur kota 3D OSM/Three.js di [`3d-studio-lab`](file:///C:/Mirza%20Personal/3d-studio-lab).

Kembali ke [[Home]] · Playbook terapan: [[18-Playbook-Prompt-dan-Pipeline-v2]] · SOP: [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]] · Papan Referensi: [[16-Papan-Referensi]]

---

## Ringkasan Eksekutif 5 Video

| # | Video / Kasus | Stack & Durasi | Metrik Kunci | Gap yang Ditutup di `3d-studio-lab` |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Porsche 911 GT3 RS (992)**: Opus 5.5 vs 5.6 | Procedural Blender (`720×1280` letterbox, `14.77s`) | 5 langkah monolithic loft vs **8 langkah SubD + Zebra + Panel Split** | Mengganti anti-pattern *single loft + Boolean* di `models/skyline_r34/build_r34.py` |
| **2** | **Desert Nomad**: *First Prompt* vs *Final Prompt* | `Opus 5.6 + Blender` (`576×648`, `15.03s`) | Wipe 5 pass (*Final → Wireframe → Clay/AO → Direct PBR → Volumetric*) | Template prompt **4-layer staging** & protokol QA multi-pass |
| **3** | **Koenigsegg One:1 1v1**: `6.3 Astra ULTRA` vs `Opus 5.6 MAX` | `Blender` (`720×1280`, `15.10s`, `@aieverything34`) | `125,922` tok / `23m 16s` / `$47.94` vs **`2,543,276` tok / `6h 13m 28s` / `$131.24`** (`20.2×` token) | **7 standar mikro-rekayasa** & loop QA per sub-assembly |
| **4** | **Jakarta 3D City** | `Claude Opus 5.6 + three.js + OpenStreetMap + Remotion + ElevenLabs` (`1280×720`, `62.30s`) | **`48,378` bangunan OSM**, `1,869` frame @ `30 fps`, 4 mode shader kota, terowongan MRT 3-tahap | Arsitektur shader kota multi-mode, HUD georeferensi, *wet planar reflector*, & MRT/SCBD |
| **5** | **Walkable 3D City: Rome & Florence** | `Claude Code + Blender + Three.js` (`1920×1080`, `139.87s`, silent) | Roma: **`70,368` bangunan**, `29,270` pohon, `5,716` detail (`1.5 km`), **`6.4M` tris**, `~96h` Claude / `2.5h` manusia / `~$29`; Florence: **`27,898` bangunan dalam `6s`** | Pipeline kota berparameter `(lat0, lon0)` + interpolasi tinggi + *tree detection* ESRI + LOD browser |

---

## 1. Video 1 — Porsche 911 GT3 RS (992): Opus 5.5 vs Opus 5.6

Sumber: `opus 5.6 MODELING #fyp #claude #xyzcba #paragoninteractive #robloxdev.mp4` (`720×1280`, `30 fps`, `14.77s`, tanpa voiceover). Konten widescreen berada di `y=437..842` dengan overlay meme `OPUS 5.5: 🤮🤢` + `UGLY` (`0.00–4.80s`), `ANTHROPIC:` (`4.88–7.70s`), dan `ENTER OPUS 5.6:` (`7.75–8.60s`).

![[attachments/bedah-video/v1_opus55_vs_56_pipeline.jpg]]

### A. Pipeline Opus 5.5 (`0.00–4.80s`) — 5 Langkah (Anti-Pattern)

| Step | Waktu | Judul Verbatim | Subtitle Verbatim (`[...]` tertutup `UGLY`) | Teknik & Akar Kegagalan |
| :-: | :--- | :--- | :--- | :--- |
| **01** | `0.00–0.68s` | `REFERENCE > CHARACTER LINES` | `8 photos measured · 11 longitudinal [...] x 1[...]` | Rib *cross-section* padat (bukan *control cage* SubD). Sidebar kanan menampilkan 4 thumbnail referensi. |
| **02** | `0.70–1.30s` | `LOFTED BODY SHELL` | `Python lofts the lines into a 45k-verte[x surf]ace` | Lofting langsung jadi **mesh monolitik 45.000 vertex** → siluet kotak lembek, atap datar, transisi normal bergelombang. |
| **03** | `1.35–2.05s` | `BOOLEAN CUTS` | `Wheel arches, hood nostrils, intakes a[nd he]ad[lights]` | Pemotong *Boolean* destruktif (silinder/kotak oranye) langsung menghantam mesh 45k → *edge flow* hancur, n-gon, *pinching* di tiap bukaan. |
| **04** | `2.10–2.80s` | `COMPONENTS` | `Centre lock wheels, drilled discs, light[s, w]in[g...]` | Part bolt-on ditempel ke bodi tunggal tanpa *shut line* maupun kedalaman kabin nyata. |
| **05** | `2.85–3.35s` | `MATERIALS` | `Procedural paint, carbon weave, glass[, pa]nel [...]nel` | Cat silver, karbon, kaca, velg emas, & plat `GT3 RS 992` tidak bisa menyelamatkan proporsi & slot bumper vertikal yang kaku. |
| *(End)* | `3.38–4.80s` | `PORSCHE 911 GT3 RS (992)` | `Mode[lled] ent[irely...] 15 s b[uild bre]akdown` | Tetap terbaca seperti *kit car* kaku/meleleh — **masalah identik** dengan pendekatan *cube cage + Boolean* di `models/skyline_r34/build_r34.py`. |

### B. Pipeline Opus 5.6 (`4.88–14.77s`) — 8 Langkah Class-A

| Step | Waktu | Judul Verbatim | Subtitle Verbatim (100% Terbaca) | Terobosan Teknis |
| :-: | :--- | :--- | :--- | :--- |
| **01** | `4.88–5.45s` | `MEASURE` | `8 reference photos, 8 solved cameras, features traced into 3D` | Triangulasi 3D dari 8 kamera terselesaikan (*solved cameras*) → *point cloud* landmark akurat (as roda, puncak fender, pilar, atap). |
| **02** | `5.50–5.80s` | `FEATURE CURVES` | `Body lines drawn through the measured points` | Kurva *spline*/Bézier 3D mulus ditarik tepat melalui titik terukur (*beltline*, atap, *shoulder ridge*, *rocker sill*). |
| **03** | `5.85–6.30s` | `CONTROL CAGE` | `Curves joined into a low-poly quad cage` | **Low-poly all-quad SubD control cage** (ratusan quad, bukan 45k!) dengan *loop* konsentris di *wheel arch* & aliran bahu kontinu. |
| **04** | `6.35–6.95s` | `SUBDIVIDE` | `Smoothed into one surface, checked with zebra reflections` | 3 sub-tahap: SubD quad rapi → **pass refleksi zebra-stripe** untuk QA kontinuitas kurva G2/G3 *sebelum dipotong* → master clay mulus. |
| **05** | `7.00–7.45s` | `CUT PANELS` | `Skin split along the real shut lines` | Kulit master terverifikasi dipecah sepanjang *shut line* asli (bumper, kap, fender, pintu, atap, *quarter panel*, *decklid*) → pantulan tetap menyilang mulus! |
| **06** | `7.50–8.05s` | `BUILD + ASSEMBLE` | `Chassis, cabin, brakes, wheels, lamps, aero` | Kabin nyata (jok *bucket*, dashboard, setir), lantai sasis, rotor bor + kaliper, velg *center-lock*, lampu LED 4-titik multi-lapis, *swan-neck wing*, diffuser. |
| **07** | `8.10–8.55s` | `PAINT` | `Clay swapped for paint, glass, carbon and rubber` | Wipe kiri→kanan dari clay ke shader PBR otomotif: cat *clearcoat*, kaca refraktif memperlihatkan kabin, karbon twill, karet satin, kaliper cat, stiker `GT3 RS`. |
| **08** | `8.62–14.77s` | `911 GT3 RS` | `Modelled from scratch in Blender` | Showcase studio gelap 4 varian/sudut: White/Blue wheels, Arctic Grey Weissach (karbon kap+atap, velg Neodyme), White/Pyro Red, Shark Blue/Pyro Red (`S GT 3 RS`). |

```mermaid
flowchart LR
    A["01 Measure (8 solved cameras)"] --> B["02 Feature Curves"]
    B --> C["03 Low-Poly Quad Control Cage"]
    C --> D["04 SubD + Zebra Continuity QA"]
    D --> E["05 Cut Panels (Real Shut Lines)"]
    E --> F["06 Build + Assemble (Cabin/Aero/Brakes)"]
    F --> G["07 Calibrated PBR Shaders"]
    G --> H["08 Studio Showcase"]
```

---

## 2. Video 2 — Desert Nomad: `First Prompt` vs `Final Prompt` (`Opus 5.6 + Blender`)

Sumber: `Chính những câu prompt tệ hại của bạn là lý do khiến Claude Opus 5.6.mp4` (`576×648`, `30 fps`, `15.03s`). Model dan engine **sama persis** (`Opus 5.6 + Blender`); satu-satunya pembeda adalah kualitas spesifikasi prompt.

![[attachments/bedah-video/v2_desert_5pass_prompt_diff.jpg]]

### A. Wipe 5 Render Pass (`0.00–7.50s`, Frame Atas)

1. **`0.00–1.70s` — Final Composited Render:** Badai pasir volumetrik, debu berterbangan, glare matahari rendah (*contre-jour*), dan grading hangat AgX/Filmic.
2. **`1.75–3.75s` — Dark Wireframe-on-Shaded Topology:** Terlihat grid terrain *dense subdivided quad*, jubah *cloth sim* beresolusi tinggi dengan lipatan angin multi-frekuensi, serta siluet reruntuhan *kitbash* kompleks.
3. **`3.25–5.25s` — Untextured Clay / AO + Cavity:** Bukti kepadatan geometri murni — riak angin bukit pasir, kerikil, drum logam bergelombang setengah terkubur, tiang bendera compang-camping, ransel + tali kulit, bangkai struktur industri/sci-fi (kanan), benteng menara + jembatan/viaduct + mesa (kiri).
4. **`4.40–6.50s` — Direct PBR Shaded (Tanpa Volumetrik/Kabut):** Warna pasir oker, logam karat, kain kusam, dan langit cerah. Menunjukkan betapa "kering/CG"-nya geometri bagus sekalipun sebelum kabut atmosfer & partikel debu ditambahkan.
5. **`5.75–7.50s` — Volumetrics + Wind-Blown Sand Plumes + Glare:** *Aerial perspective* memisahkan FG/MG/BG, lembar badai pasir melintasi puncak bukit, bloom matahari rendah, dan *color grading* sinematik.

### B. Tabel Perbandingan 6 Sumbu

| Dimensi | `First Prompt` (Bawah) | `Final Prompt` (Atas) |
| :--- | :--- | :--- |
| **Karakter & Rig** | Manekin balok/silinder polos, bahu kotak abu-abu, jalan kaku tanpa perlengkapan. | Nomad berlapis: boot/kaki bersegmen, ransel bergerigi + tabung/antena, tudung, tali kulit menjuntai, postur mendaki berat. |
| **Kain & Gerak Sekunder** | Jubah merah datar low-poly, tepi lurus sempurna, tekukan sinus kaku. | Simulasi *quad cloth* resolusi tinggi, lipatan turbulen multi-frekuensi, tepi robek/compang-camping, pita & 3+ bendera satu medan angin. |
| **Terrain & Mikro-Relief** | 3–4 bukit Perlin/sinus licin oranye polos tanpa batu/riak. | *Multi-scale displacement*: bukit makro + riak angin anisotropik nyata di FG + sebaran kerikil & gundukan debris. |
| **Depth Staging & Kitbashing** | Cakrawala kosong (hanya 2 lapis: karakter + bukit + gradien langit). | **4 lapis kedalaman**: **FG** riak pasir/drum/bendera → **MG** lembah + bangkai hull/truss besar → **BG** benteng multi-menara + viaduct + mesa → **Sky** sumbu matahari backlight. |
| **Pencahayaan & Shader** | Matahari samping tinggi, bayangan datar steril, biru langit & merah plastik jenuh. | *Golden-hour backlight* (*contre-jour*), *rim light* kuat di jubah/bahu, PBR karat/kulit/pasir kusam dengan palet oker/umber kohesif. |
| **Volumetrik & Komposit** | Nol (udara jernih tanpa isyarat jarak/partikel). | *World/local volumetric haze*, plume pasir animasi di punggung bukit, glare matahari, *tone mapping* filmik. |

---

## 3. Video 3 — Koenigsegg One:1 1v1 (`6.3 Astra ULTRA` vs `Opus 5.6 MAX`)

Sumber: `comment !Prompt for prompt, one-shot prompt 1v1 Koenigsegg One-1 - As.mp4` (`720×1280`, `30 fps`, `15.10s`, watermark `@aieverything34`).

![[attachments/bedah-video/v3_koenigsegg_1v1_details.jpg]]

### A. Telemetri HUD Verbatim

| Metrik | `6.3 Astra ULTRA × Blender` (Atas) | `Opus 5.6 MAX × Blender` (Bawah) | Rasio |
| :--- | :---: | :---: | :---: |
| **Generated Tokens** | `125,922` | **`2,543,276`** | **20.2×** |
| **Elapsed Time** | `23m 16s` | **`6h 13m 28s`** | **16.0×** |
| **Cost** | `$47.94` | **`$131.24`** | **2.74×** |

### B. Perbandingan 9 Sudut Close-Up

| # | Sudut (`Waktu`) | `6.3 Astra ULTRA` (Atas) | `Opus 5.6 MAX` (Bawah) |
| :-: | :--- | :--- | :--- |
| **1** | **Front 3/4** (`0.0–1.8s`) | Siluet dikenali, hidung agak datar/panjang, strip tengah abu-abu matte tanpa anyaman karbon, pencahayaan agak datar. | Stance One:1 akurat, kanopi melengkung tajam, *spine* karbon glossy ber-clearcoat, *dual canard* merah tajam & *venturi splitter*, pantulan softbox halus. |
| **2** | **Headlight & Hood Seam** (`2.0–3.2s`) | Bezel datar + proyektor + 5–6 titik LED jarang, ventilasi kap tampak ditempel, *shut line* seperti garis tipis tanpa bevel. | **Lampu multi-lapis asli**: busur LED DRL kontinu, sirip karbon internal, proyektor kaca/krom, lensa polikarbonat bening. Anyaman karbon 2×2 twill ber-clearcoat + tulisan merah `Koenigsegg` + **celah panel fisik ber-bevel** menangkap *catchlight*. |
| **3** | **Front Wheel / Brakes / Canards** (`3.5–4.8s`) | Velg 5-spoke abu-abu matte polos, teks sidewall putih datar, kaliper rata, *fender vent* slot hitam tanpa bevel. | **Velg karbon Aircore 5-spoke** dengan anyaman searah + hub *center-lock* logam; sidewall `MICHELIN` timbul hitam-di-atas-hitam; rotor keramik bor + tekstur aus radial + kaliper 3D `Koenigsegg` berbaut; *intake mesh* honeycomb terbuka + `fender exit duct` ber-bevel. |
| **4** | **Side Intake & `One:1`** (`5.0–6.8s`) | Tonjolan plastik hitam buram tanpa *grille* tembus; badge di panel hitam datar; *side skirt* lurus sederhana. | Intake cekung multi-bidang dengan *aero divider* karbon + pinstripe merah menuju **grille radiator heksagonal 3D asli**; badge perak/merah `One:1` di atas karbon glossy; interior kokpit terlihat lewat kaca lengkung. |
| **5** | **Hood & Fender Louvers** (`7.0–8.2s`) | *Shortcut* tonjolan solid tertutup menempel di atas fender putih; duct kap berupa tutup mesh ditempel. | **Bukaan benar-benar tembus bodi**: bingkai karbon cekung + **7 bilah louver karbon tipis melengkung** dengan celah udara asli memperlihatkan rongga gelap ducting; NACA duct menyatu mulus ke lengkungan kap. |
| **6** | **Roof Scoop & Carbon** (`8.5–9.8s`) | Strip atap abu-abu satin tanpa anyaman; *roof scoop* agak gemuk/tumpul. | *Spine* karbon twill/herringbone *mirror-clearcoated* membelokkan highlight softbox; *roof scoop* tipis ber-bevel tajam dengan mulut gelap dan strip merah pengapit. |
| **7** | **Rear Wing & Engine Deck** (`10.0–11.2s`) | Pylon tebal matte, airfoil abu-abu datar, ventilasi *quarter* tertutup, *engine deck* dangkal. | Sayap *top-mount swan-neck* karbon glossy + endplate merah, **batang aktuator hidrolik logam terlihat di bawah sayap**, ventilasi multi-bilah terbuka, dan **kaca engine bay cekung memperlihatkan plenum V8 di dalam**. |
| **8** | **Rear Hex Mesh / Exhaust / Diffuser** (`11.5–12.8s`) | Mesh heksagonal buram dengan dinding hitam solid di belakang; **plat `One:1` hilang**; knalpot kotak bergaris biru/oranye aneh; diffuser dangkal. | **Mesh heksagonal sel besar terbuka** dibingkai bezel merah **memperlihatkan manifold knalpot twin-turbo, pipa intercooler, & heat shield perak di baliknya**; plat `One:1` titanium/karbon; finisher knalpot titanium 3D-print + logo `One:1`; diffuser Venturi dalam multi-strake. |
| **9** | **Rear 3/4** (`13.0–15.1s`) | Terbaca seperti model game balap LOD1/LOD2 yang rapi. | Terbaca seperti foto pers studio resmi Koenigsegg. |

### C. 7 Standar Mikro-Rekayasa (LOD1 → Foto Studio)

1. **Cut-Through Hollow Depth** — jangan menempel stiker/benjolan hitam untuk louver/grille; potong kulit asli & bangun rongga mekanis di baliknya.
2. **Physical Beveled Panel Shut Lines** — celah fisik `1.5–3 mm`, *return flange* gelap, bevel `0.5–1.5 mm` agar softbox menangkap kilau di tepi panel.
3. **Clearcoated Directional Carbon Weave** — anyaman 2×2 twill searah UV di bawah `Coat Weight = 1.0` (`Roughness ~0.03–0.08`, `IOR 1.5`).
4. **Multi-Layer Transparent Enclosures** — kaca luar (`IOR 1.49–1.52`) membungkus reflektor/LED, plenum mesin, dan interior kokpit nyata.
5. **Hero Mechanical Jewelry** — velg karbon, baut center-lock, rotor bor bertekstur radial, kaliper 3D, sidewall timbul, aktuator sayap.
6. **Class-A Continuous Curvature Across Panels** — semua panel dipotong dari 1 *guide surface* terverifikasi Zebra.
7. **Calibrated Studio Softbox Lighting** — *area light* besar memancarkan pita highlight kontinu di sepanjang atap, bahu, dan *wheel arch*.

---

## 4. Video 4 — Jakarta 3D City (`Claude Opus 5.6 + three.js + OpenStreetMap`)

Sumber: `Jakarta 3D city made with AI, Claude Opus 5.6, three.js, OpenStreetMa.mp4` (`1280×720`, HEVC `30 fps`, `1,869` frame, `62.30s`, AAC stereo `44.1 kHz`).

> [!INFO] Bukan App Interaktif — Melainkan Film Pendek Deterministik
> Video 4 **tidak memiliki kontrol GUI interaktif** (tidak ada slider, toggle layer, atau minimap). Ia adalah film pendek *surveillance-thriller* `62.3s` yang dirender frame-demi-frame lewat **Remotion** (`FR 000089`–`001686` = `Math.round(t * 30)`), suara narasi **ElevenLabs**, dan end-card verbatim:
> `Claude Opus 5.6 + three.js + OpenStreetMap` — *"Map data © OpenStreetMap contributors. Rendered with Remotion. Voice by ElevenLabs."*

![[attachments/bedah-video/v4_jakarta_osm_shaders.jpg]]

### A. Timeline Babak demi Babak (`00:00–01:02.3`)

| Waktu | Lokasi / Header | Status / Mekanisme Visual & Shader | Narasi (`RX #`) |
| :--- | :--- | :--- | :--- |
| `00:00–00:02.0` | Intro Title | Awan badai gelap → logo `Claude Opus 5.6 + three.js + OpenStreetMap`. | Ambience hujan + sub rumble. |
| `00:02.3–00:04.2` | `JAKARTA` / `48,378 BUILDINGS, REAL MAP DATA` | **Radial Reveal** oranye mengembang dari **Bundaran HI** (monumen Selamat Datang emas + 2 cincin air mancur); `BUILDINGS 01283 → 24835`. | `RX 01`: *"This is **Jakarta**."* |
| `00:04.2–00:06.2` | `JALAN SUDIRMAN` / `HEADING SOUTH` | Terbang supersonik (`5800 KM/H`) melewati teks 3D `JAKARTA`, hujan deras, jejak lampu mobil, *motion blur* + glitch RGB. | *"Rebuilt in code."* |
| `00:06.2–00:08.8` | `MRT LINE 1` / `TO BLOK M` | Mengunci **viaduct layang MRT Line 1** + kereta biru/putih bergerak menuju Blok M (`BUILDINGS 48378`). | `RX 02`: *"Someone is **hiding** in it."* |
| `00:08.9–00:11.1` | `MELAWAI VI` / `STREET LEVEL` | Turun ke jalan sempit `ALT 2.4 M` dipenuhi neon/signage toko & aspal basah. | `RX 03`: *"Blok M."* |
| `00:11.2–00:14.0` | `LITTLE TOKYO` / `TIME STOPPED` | **LED Pixel-Matrix Dissolve** → diorama Little Tokyo: hujan beku di udara, lampion *chochin* oranye, signage (`NASI GORENG`, `BAKSO`, `KARAOKE`, `たこ焼き`, `うどん`, `酒場`, `KOPI`, `HOTEL`, `LAUNDRY` terbalik), refleksi jalan basah, 30+ pejalan berpayung, bracket biometrik wajah (`FACES CHECKED 00002 → 00006`). | `RX 03–04`: *"Little Tokyo. **Nobody move.**"* |
| `00:14.1–00:17.2` | `MELAWAI RAYA` / `SWEEPING` | Tarikan drone vertikal memperlihatkan grid Blok M Plaza + **kubah radar cyan** + sapuan ID (`FACES CHECKED 16976`). | `RX 05`: *"Check every face."* |
| `00:17.3–00:19.8` | `MELAWAI RAYA` / `CROWD DENSITY` | **Mode Thermal 3D**: gedung menjadi ungu-hitam + garis tepi lavender; jaringan jalan naik jadi **peta kontur ketinggian thermal** (magenta → merah muda → kuning-putih). | `RX 06`: *"Follow the **heat**."* |
| `00:19.9–00:26.7` | `SCBD` / `SCANNING EVERY FLOOR` | Orbit klaster SCBD (`THE ENERGY`, `PACIFIC CENTURY PLACE`). **Laser Horizontal Floor-Slice X-Ray**: di bawah garis putih-emas, gedung jadi wireframe cyan transparan memperlihatkan pelat lantai & kolom (`FLOORS CHECKED 0138 → 3312`). | `RX 07–09`: *"**Not here.** SCBD. Check every floor. **Clear.**"* |
| `00:26.8–00:35.6` | `MRT ISTORA` / `PLATFORM → TRAIN` | Menukik lewat Semanggi ke bawah tanah (`DEPTH 014.0 M`). Stasiun Istora (pilar garis biru, PSD, strip taktil kuning, LED langit-langit refleksi lantai) → meluncur menembus kereta **Ratangga** (`PASSENGERS CHECKED 0009 → 0214`). | `RX 10–12`: *"Going under. MRT Istora. Check the train. **Nothing.**"* |
| `00:35.8–00:41.7` | `MRT LINE 1 → PHASE 2A` | **Terowongan 3-Tahap**: (1) beton jadi + rel (`9.6 → 7.9 KM`), (2) *under construction* dinding TBM oker + rusuk oranye tanpa rel (`6.7 → 3.0 KM`), (3) *plan data only* murni **wireframe CAD emas** di ruang gelap (`1.8 → 0.0 KM`). | `RX 13–14`: *"This tunnel... **isn't finished** yet. We're going anyway."* |
| `00:41.8–00:55.9` | `KOTA TUA` / `FATAHILLAH SQUARE` | Hero model **Museum Sejarah Jakarta (Stadhuis)**, sepeda ontel, refleksi batu basah → **pemadaman berantai** (`LIGHTS ON 2433 → 0001`) menyisakan **1 lampu meja hangat** pada developer ber-hoodie/tracksuit di depan laptop (`SUBJECT MATCH 99.8%`). | `RX 15–19`: *"Kota Tua... **Cut the power.** **One light** is still on. **Match.** He's not hiding."* |
| `00:56.0–01:02.3` | `BUILDING JAKARTA` → Loop | Zoom ke layar laptop (`jakarta / film.tsx` + `Timeline` Remotion + viewport live) → menembus layar kembali ke Bundaran HI (*seamless infinite loop*) + end credits. | `RX 20`: *"He's **building it.**"* |

*(Catatan: Monas, GBK, kanal/sungai, dan pepohonan tidak muncul sebagai setpiece utama di film ini.)*

### B. Inventaris 9 Elemen HUD Taktis (Remotion 2D Overlay)

1. Bingkai *corner L-brackets* 1 px putih.
2. Header lokasi + subjudul beat oranye (`#E84A27` / `#FF4D2E`).
3. *Compass heading tape* atas-tengah tersinkron yaw kamera (`000°–359°`).
4. Telemetri georeferensi kanan-atas: `20:10:06–20:11:00 WIB`, **WGS84 DMS nyata** (`6°11'22.0"S, 106°49'23.5"E`), **`ALT` yang otomatis berubah menjadi `DEPTH`** saat `y < 0`, `SPD`, dan indeks frame `FR`.
5. Checklist `SEARCH AREAS` kiri-bawah (`BLOK M`, `SCBD`, `MRT ISTORA`, `KOTA TUA`: `WAIT → SCAN → CLEAR / MATCH`).
6. Kotak subtitle `RX 01–20` dengan *waveform* audio live + efek *cipher-scramble typewriter*.
7. Counter metrik kontekstual kanan-bawah (`BUILDINGS`, `FACES CHECKED`, `FLOORS CHECKED`, `PASSENGERS CHECKED`, `TO KOTA TUA`, `LIGHTS ON`, `CONFIDENCE`).
8. Anotasi 3D *world-to-screen* (`FACE #### READING %`, `THE ENERGY FLOOR 32/71`, node ID keramaian).
9. Kode diegetik di layar laptop `jakarta / film.tsx` *(pseudocode puitis — di produksi nyata wajib di-batch, jangan 48k `new Mesh()`!)*:
   ```ts
   // Jakarta, rebuilt in code
   import * as THREE from 'three';

   const city = await load(
     'openstreetmap/jakarta'
   );

   for (const b of city.buildings) {
     const g = extrude(b.shape, b.h);
     world.add(new Mesh(g, glass));
   }

   rain(world, {drops: 9000});
   people(world, melawai);
   train(world, 'MRT Line 1');

   camera.fly([
     bundaranHI, blokM, scbd,
     istora, kotaTua,
   ]);

   hide(me, 'fatahillah');
   render(world);
   ```

### C. Arsitektur Teknis Kunci
- **4 Shader Kota Terpadu:** (1) *Radial reveal distance-field*, (2) *Thermal violet + edges*, (3) *SCBD floor-slice X-Ray* (`fract(y/floorHeight)`), (4) *Radial blackout* (`uEmissivePower`).
- **Refleksi Basah:** *planar reflection* ber-normal riak halus di Little Tokyo, peron Istora, dan Fatahillah.
- **Hujan `9,000` Partikel:** bisa dihentikan seketika (`uTimeScale = 0`) untuk efek `TIME STOPPED`.
- **Post-Processing:** Bloom selektif, *velocity radial motion blur*, *RGB chromatic glitch*, *LED pixel mosaic dissolve*, vignette, dan ACES Filmic.

---

## 5. Video 5 — Walkable 3D City: Rome & Florence (`Claude Code + Blender + Three.js`)

Sumber: `How To Build A walkable 3rd City with Claude Code and Blender_#skill.mp4` (`1920×1080`, `30 fps`, `139.87s`, tanpa stream audio — seluruh narasi tampil dalam subtitle karaoke terbakar).

![[attachments/bedah-video/v5_rome_6steps_browser.jpg]]

### A. Prompt & Parameter Koordinat
- Kartu prompt `CLAUDE CODE` (`00:08–00:09`):
  > `Build Rome in Blender, from free maps and data.`
- Koordinat asal:
  - **Roma:** `41.8902° N`, `12.4922° E` (Colosseum)
  - **Florence:** `43.7696° N`, `11.2558° E` (pusat bersejarah / Duomo)

### B. Arsitektur 6 Langkah (`THE SIX STEPS`)

| Step | Judul | Sumber Data & Teknik | Metrik Tampil di Layar |
| :-: | :--- | :--- | :--- |
| **01** | **Ground** | **NASA free elevation data** membentuk kontur bukit/lembah + **OpenStreetMap** untuk sungai (Tiber), jalan, taman, dan footprint bangunan. | **`70,368` outlines** (`$0` biaya data) |
| **02** | **Buildings** | Ekstrusi seluruh poligon footprint OSM menjadi blok 3D secara terprogram di Blender. | Roma `70,368` blok · Florence `27,898` blok dalam **`6 s`** |
| **03** | **Heights** | **9 dari 10 bangunan OSM tidak punya data tinggi.** Solusi: **interpolasi tetangga spasial** (mis. tetangga `29 m, 10 m, 27 m, 26 m` → prediksi `29 m`; di antara dua blok 6 lantai → `28 m`). | Menutup celah ~90% data tinggi hilang |
| **04** | **Satellite + Trees** | **ESRI World Imagery** ditempel ke terrain; skrip memindai foto satelit untuk mendeteksi tajuk pohon hijau lalu menempatkan pohon 3D di setiap titik deteksi. | **`29,270` pohon 3D** |
| **05** | **Detail** | Karena terlalu berat untuk seluruh kota, detail penuh dibatasi dalam **radius `1.5 km`** dari Colosseum: atap genteng miring, jendela cekung dengan daun jendela bervariasi sudut, balkon besi tempa, perabot jalan, plus rekonstruksi utuh **Colosseum** (velarium, patung tier 2–3, spanduk/perisai, nomor gerbang `LVII`/`LVIII`, Arch of Constantine). | **`5,716` bangunan detail** (`1.5 km`) · **`80` lengkungan** Colosseum |
| **06** | **In the browser** | Kota dipotong menjadi **tile spasial** untuk streaming Three.js, **3 tingkat LOD** (`Near: full detail`, `Farther: simpler`, `Far: simplest`), **dynamic resolution scaling** saat GPU kewalahan, kontrol **`WASD` Fly & Walk**, serta **8 preset kamera (`[1]`–`[8]`) + Tour (`[T]`)**: `[1] Three-quarter aerial`, `[2] Over the Colosseum`, `[3] South e[ntrance]`, `[4] By a cafe`, `[5] Top seats`, `[6] Arena floor`, `[7] Tier 2 statue`, `[8] The city from 2 km`, `[T] Tour of the views`. | **`6.4 million` triangles** live di tab browser |

### C. Biaya, Waktu & Portabilitas (`WHAT IT TOOK`)
- **`ABOUT 96h`** *of Claude working*
- **`2.5h`** *of me typing*
- **`ABOUT $29`** *on my plan*
- Bukti portabilitas: mengganti 2 angka koordinat (`41.8902, 12.4922` → `43.7696, 11.2558`) langsung menghasilkan **Florence** (`27,898 BUILDINGS`, plain blocks) dalam **`6 s`** dari kode yang sama.

> [!WARNING] Reality Check Video `#skill` (Yang TIDAK Ditampilkan di Layar)
> Walaupun nama file memuat `#skill`, video ini **tidak pernah menampilkan**:
> - isi `SKILL.md`, *slash command*, sesi CLI Claude Code, ataupun konfigurasi **MCP** (Blender MCP / Playwright);
> - struktur folder, kode Python/JS, viewport UI Blender, URL repo GitHub, maupun atribusi pembuat;
> - nama pasti dataset NASA DEM (SRTM vs NASADEM), zoom ESRI, rumus k-NN/IDW tinggi, metode segmentasi tajuk pohon, fisika tabrakan *Walk mode*, maupun cara loop verifikasi visual selama `96h`.
>
> Di `3d-studio-lab`, celah tersebut kita lengkapi secara nyata lewat [AGENTS.md](file:///C:/Mirza%20Personal/3d-studio-lab/AGENTS.md), [SKILL.md](file:///C:/Mirza%20Personal/3d-studio-lab/.claude/skills/3d-studio-pipeline/SKILL.md), dan upgrade [inspect_glb.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/inspect_glb.py).
