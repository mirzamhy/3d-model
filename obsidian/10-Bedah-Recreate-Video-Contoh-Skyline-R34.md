---
title: Bedah Teknis — Cara Recreate Video Contoh IG (Skyline GT-R R34)
tags:
  - skyline
  - pipeline
  - threejs
  - blender
  - tutorial
created: 2026-12-22
---

# 10 — Bedah Teknis: Cara Recreate Video Contoh IG (Skyline GT-R R34)

Catatan ini membedah secara rinci **setiap trik teknis, shader GLSL, pemodelan `bpy`, koreografi 13 shot kamera, dan sinkronisasi audio** untuk merecreate video contoh IG (`aishift.id`) menjadi [skyline_r34_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/skyline_r34_reel.mp4) (`20.000s`, 600 frame, `17,84 MB`).

Kembali ke [[Home]] · SOP Umum: [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]] · Ringkasan proyek: [[03-Proyek-Skyline-R34-dan-WALLE]].

![[attachments/skyline_verify_strip.png]]

---

## 1. Reverse-Engineering Anatomi Video Contoh

Dari analisis video referensi IG, formula visual yang membuat video terasa "viral & sinematik" terdiri dari **4 elemen**:
1. **Kontras Before → After yang kuat:** dibuka dengan viewport *clay pastel* matte (mirip mode *Solid → Color: Random* di Blender) agar penonton langsung paham ini 3D prosedural.
2. **Hook intro singkat (`0.0–3.1s`):** overlay **`Blender → Three.js`** di ruang langit atas tanpa menutupi kap mesin.
3. ***Camera-Locked Beat Drop* (`7.60s`):** perpindahan dunia terjadi **saat posisi kamera, target, dan FOV 100% identik** di sudut 3/4 depan kiri → otak penonton membaca transisi sebagai perubahan realitas instan!
4. **Pacing dinamis 13 shot:** *close-up* velg berputar, pantulan lampu belakang merah di aspal basah, lalu ditutup *crane climb → top-down drone tracking*.

---

## 2. Langkah 1 — Pemodelan `skyline_r34.glb` di Blender 5.2

File skrip: [build_r34.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/build_r34.py) (2.100+ baris prosedural).

- **Bodi & Kaca Berbasis Kurva (`all-quad cage`):**
  - Tinggi profil dikontrol oleh fungsi parametrik `r34_body_heights(y)`, `r34_planform_front_y`, `r34_planform_rear_y`, `r34_body_point(sx, sy, sz)`, dan `r34_canopy_point`.
  - Grid *all-quad* (`make_all_quad_cage_obj`) menghasilkan topologi bersih untuk `SUBSURF(2)` + `add_weighted_normal` agar pantulan cat silver mengkilap tanpa garis kusut (*pinching*).
- **Cutout Presisi via Boolean:** `make_rounded_cutter`, `make_cyl_cutter`, `make_yz_prism_cutter`, dan `apply_bool_diff` melubangi kisi intercooler bumper depan, rumah lampu, dan ruang roda.
- **Tekstur 2F2F & Karbon via NumPy:** `create_2f2f_livery_textures(size=2048)` dan `create_carbon_weave_textures(size=256)` langsung di-*pack* via `pack_numpy_image`.
- **Detail 3D & Raycast:** `add_3d_text_to_bm` untuk pelat nomor **`BNR 34`**, `raycast_body()` agar lampu belakang & emblem menempel presisi ke permukaan bodi.
- **Trik Pemisahan Roda vs Kaliper:**
  ```js
  // video-skyline/scene.js (setupRealCar)
  if (topName.startsWith('Wheel_')) {
    realWheelGroup.add(node);
    realWheels.push(node);      // IKUT BERPUTAR!
  } else if (topName === 'Brake_Calipers') {
    realWheelGroup.add(node);   // DIAM di sumbu roda -> kaliper Brembo emas tetap tajam!
  } else {
    realChassis.add(node);
  }
  ```

---

## 3. Langkah 2 — Ilusi Kecepatan *"Infinite Treadmill"* (`wrapZ`)

Daripada menggerakkan mobil sejauh ratusan meter (yang merusak presisi bayangan & butuh hutan super panjang), **mobil diam di `Z = 0`**, sementara seluruh dunia digulung ke arah **`+Z`**:
- Jalan, garis putus-putus, *guardrail*, tiang reflektor oranye, pohon hutan, dan partikel hujan dihitung posisi Z-nya dengan modulo `wrapZ(z0, dist)`.
- Roda berputar sinkron dengan kecepatan jalan menggunakan rumus fisika keliling lingkaran:
  $$\theta_{\text{wheel}} = \frac{\text{dist}}{R_{\text{wheel}}}, \quad R_{\text{wheel}} = 0.326\text{ m}$$
- Keuntungan: *shadow frustum*, *Reflector*, dan *SpotLight* selalu berada tepat di sekitar mobil dengan ketajaman maksimum!

---

## 4. Langkah 3 — Custom GLSL Wet Asphalt `Reflector` Shader (`WetRoadShader`)

Diambil langsung dari [video-skyline/scene.js](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/scene.js) (baris `450–589`):
- **Mengapa pakai *custom shader*?** `Reflector` bawaan Three.js hanya memantulkan cermin datar kaku & langsung menulis sRGB. Kita menimpanya dengan shader **Linear HDR** tanpa *internal tonemap*:
  1. **Puddle Mask & Tire Tracks:** `fbm` + `vnoise` digabung dua jalur ban kiri-kanan (`p.x ± 0.78`).
  2. **Rain Ripple Distortion:** gelombang tipis berbasis `uTime` & `zScroll`.
  3. **9-Tap Cohesive Longitudinal Blur:** mencegah refleksi pecah jadi titik-titik putus saat *puddle* tipis:
     ```glsl
     float xDist = (macro - 0.5) * 0.008 + (grain - 0.5) * 0.003 + rip;
     float ySpread = mix(0.011, 0.0028, puddles);
     // 9 sampel vertikal rapat (bobot 0.07, 0.10, 0.12, 0.14, 0.14, 0.14, 0.12, 0.10, 0.07)
     ```
  4. **Fresnel Weighting:** refleksi gelap saat dilihat dari atas (*top-down* finale) dan mengkilap seperti kaca di sudut rendah 3/4!
  5. **Light Pools & Under-Car AO:** kolam cahaya putih di depan (`-Z`), pendar merah lembut di belakang (`+Z`), dan *ambient occlusion* elips gelap di bawah kolong mobil.
- **Optimasi:** `Reflector` cukup di-update **1× per frame** (bukan per *sub-sample*).

---

## 5. Langkah 4 — Cahaya Volumetrik, Hujan, Semprotan & Motion Blur

- **Headlight Beams (`beamConeMat`):** dua kerucut silinder terbuka (`CylinderGeometry(0.10, 1.55, 17.5)`) dengan `AdditiveBlending` & *Fresnel edge fade* (`pow(abs(dot(vNormal, vViewDir)), 1.75)`).
- **Tight Light Decay:** `PointLight` belakang diberi `distance = 3.0, decay = 2.0, intensity = 1.8` agar cahaya merah **tidak bocor (*bleed*) ke velg depan**.
- **Semprotan Air Roda:** `76` `sprayParticles` (24×2 ban belakang + 14×2 ban depan) dengan *drift* & *fade* deterministik.
- **3-Sub-Sample Motion Blur tanpa Hujan Dobel:**
  - `SUB_SAMPLES = 3`, `SHUTTER_HALF = 0.008`.
  - **`320` garis hujan (`rainMesh`) hanya dirender pada *center sub-sample*** supaya hujan tetap tajam 1 lapis, tidak berbayang 3 kali!
- **Tuning Bloom HDR:** `UnrealBloomPass` dinaikkan *threshold*-nya bertahap `0.90 → 2.25 → 3.0` + `clearcoatRoughness: 0.24` untuk melenyapkan titik pantulan putih kotak di kap mesin.

---

## 6. Langkah 5 — Koreografi 13 Shot & *Camera-Locked Beat Drop*

Daftar eksak dari `SHOTS` di [video-skyline/scene.js](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/scene.js):

| Shot | Waktu | Pass | Sudut / Pergerakan |
| :---: | :---: | :---: | :--- |
| 1 | `0.00–1.70s` | Clay | Wide crane turun depan (`z: -10.4 → -6.5`, ruang atas utk teks intro) |
| 2 | `1.70–3.00s` | Clay | 3/4 depan kiri rendah |
| 3 | `3.00–4.80s` | Clay | Close-up velg depan kiri & kaliper |
| 4 | `4.80–6.50s` | Clay | Sweep belakang kanan → kiri (sayap GT & lampu bulat R34) |
| **5** | **`6.50–7.60s`** | **Clay** | **Lock-on berakhir tepat di `pos = [-3.05, 1.12, -6.85]`, `look = [0, 0.54, 0]`, `fov = 48`** |
| **6** | **`7.60–8.80s`** | **Real** | **Beat Drop! Mulai tepat di `pos = [-3.05, 1.12, -6.85]`, `look = [0, 0.54, 0]`, `fov = 48`** |
| 7 | `8.80–9.90s` | Real | 3/4 belakang kiri (refleksi merah di aspal basah) |
| 8 | `9.90–10.90s` | Real | Close-up velg TE37 muter (*motion blur*) & kaliper Brembo emas tajam |
| 9 | `10.90–12.00s` | Real | Head-on *aggressive* melawan *beam* lampu depan |
| 10 | `12.00–12.80s` | Real | Panning cepat samping kiri |
| 11 | `12.80–14.80s` | Real | Sweep belakang (knalpot titanium & pelat `BNR 34`) |
| 12 | `14.80–16.50s` | Real | Tarikan sudut naik dari 3/4 depan kiri |
| 13 | `16.50–20.00s` | Real | `catmullRomVec3` *crane climb → high top-down tracking finale* |

- **Efek *Impact Shake* pada `7.60s`:** getaran meluruh cepat `exp(-dt * 11.5)` selama `0.38s`, disusul getaran halus aspal (`±0.004 m`) di seluruh Pass 2.

---

## 7. Langkah 6 — Audio 126 BPM (`make_audio.py`) & Hasil Verifikasi

- [make_audio.py](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/make_audio.py) menghasilkan [audio.wav](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/audio.wav) (`20.000s`, `48 kHz` stereo, peak `-1.00 dBFS`): drum *cowbell*/kick/snare 126 BPM + atmosfer hujan + dengung mesin RB26.
- Video final [skyline_r34_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/skyline_r34_reel.mp4): `h264 720×1280 @ 30 fps`, `600` frame, `17,84 MB`, `7,48 Mbps`, AAC `48 kHz` stereo.

Lanjut ke studi kasus kedua: [[11-Bedah-Recreate-Video-Bandara-Juanda]].
