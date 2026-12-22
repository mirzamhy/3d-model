---
title: Bedah Teknis — Cara Membangun Video Bandara Juanda v3
tags:
  - juanda
  - pipeline
  - threejs
  - livery
  - gis
  - tutorial
created: 2026-12-22
---

# 11 — Bedah Teknis: Cara Membangun Video Bandara Juanda (`WARR / SUB` v3)

Catatan ini membedah secara mendalam **bagaimana data dunia nyata (satelit + OSM + SVG resmi) diubah menjadi 10 aset `.glb`, scene Three.js hidup, fisika takeoff B737-800, shader *scan-line wipe*, hingga MP4 960 frame**.

Kembali ke [[Home]] · SOP Umum: [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]] · Bandingkan dengan [[10-Bedah-Recreate-Video-Contoh-Skyline-R34]].

![[attachments/juanda_detailed_blueprint.png]]

---

## 1. Langkah 1 — Mengubah Peta Dunia Nyata ke Koordinat 3D Three.js

### A. Rumus Tile Satelit Web Mercator (`fetch_juanda_satellite.py`)
```python
def latlon_to_tile(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n
    return int(x), int(y)
```
Tile `256×256` dari Esri (`World_Imagery/MapServer/tile/{z}/{y}/{x}`) dijahit per zona:
- `z=15` (~4,8 m/px): overview seluruh bandara.
- `z=17` (~1,2 m/px): 4 zona (T1, T2, ATC/Cargo, RWY 28).
- `z=19` (~0,30 m/px): atap Menara ATC & `Gedung Radar`.

### B. Proyeksi `lat/lon` → Meter Lokal Sejajar Landasan (`fetch_osm_juanda_detailed.py`)
```python
def latlon_to_local(lat, lon, lat0, lon0):
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(lat0))
    return ((lon - lon0) * m_lon, (lat - lat0) * m_lat)

def rotate_pt(x, y, ang_rad):
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    return (x * ca - y * sa, x * sa + y * ca)
```
Origin diletakkan di tengah Runway 10/28 (`-7.379827, 112.786769`), lalu diputar **`+9.26°`** agar sumbu landasan lurus di `X = 0` pada Three.js.

### C. Tabel Master Koordinat Dunia Three.js (`juanda-airport/video/scene.js`)

| Objek / Aset `.glb` | Posisi `(X, Y, Z)` m | Rotasi `rotY` | Catatan Layout |
| :--- | :---: | :---: | :--- |
| **Runway 10/28** | `(0, 0.015, 0)` | `0` | `45 × 3.200 m` (incl. stopway chevron) |
| **Hero Garuda B737-800** | `(0, 0, 560)` → `-Z` | `0` | MLG start `Z = 560`, melaju ke RWY 10 |
| **Terminal 1 (Joglo)** | `(215, 0, 390)` | `-π/2` | Airside `-X`, kanopi *drop-off* `+X` |
| **Terminal 2 (Vaulted)** | `(-235, 0, -140)` | `-π/2` | Airside `+X` |
| **ATC Tower AirNav 63 m** | `(192, 0, 148)` | `-π/2` | Jarak bersih 52 m di selatan T1 |
| **Gedung Radar** | `(255, 0, 625)` | `-π/2` | Menara kisi baja + `Radar_Scanner` |
| **South SMR Tower** | `(-205, 0, 120)` | `+π/2` | Bilah `SMR_Bar` berputar |
| **Otoritas Bandara (6 lt)** | `(210, 0, 62)` | `-π/2` | Kompleks timur/selatan ATC |
| **Grha Satu** | `(252, 0, 198)` | `-π/2` | Antara ATC & T1 |
| **Masjid At-Taqwa** | `(310, 0, 145)` | `-π/2` | Area landside dekat plaza AirNav |
| **Cargo Warehouse A / B** | `(215, 0, -90)` / `(218, 0, -230)` | `-π/2` | Terlihat saat `GEAR UP` (`28.9s`) |
| **Boulevard Luar & Gantry** | `X = 275.2`, `Z = 312` | `0` | 3 lajur mobil + bus tepat di bawah gantry |

---

## 2. Langkah 2 — Swarm Paralel 4 Sub-Agent & Kontrak Node

Karena aset sangat kompleks, produksi dipecah ke **4 sub-agent paralel** dengan kontrak ketat:
- **Sub-agent 1:** `terminal1_juanda.glb`, `terminal2_juanda.glb`, `juanda_landmarks.glb`, `gse_props.glb`.
- **Sub-agent 2:** `atc_tower_juanda.glb` (`Aerodrome_Beacon`), `gedung_radar.glb` (`Radar_Scanner`), `south_smr_tower.glb` (`SMR_Bar`).
- **Sub-agent 3:** `b737_garuda.glb` (`Fuselage_Main`, `Fan_L/R`, `Gear_Nose`, `Gear_Main_L/R`, `Wheels_*`, `Lights_Aviation`).
- **Sub-agent 4:** `scene.html`, `make_juanda_audio.py`, `render_video.mjs`.
- Pada `scene.js`, semua prop GSE/kendaraan dinormalisasi lewat **`normalizeToOrigin()`** sehingga `box.min.y === 0.000` (anti melayang / tenggelam).

---

## 3. Langkah 3 — Pipeline Livery 4K Resmi, Kloning 2K & Fix Mesin Bulat

- **Vektor Resmi → 4K:** `Garuda_Indonesia_Logo.svg`, `SkyTeam_logo.svg`, `Lion_Air.svg`, `Citilink_Logo.svg` dirasterisasi transparan di Chrome headless lalu ditempel ke canvas **`4096×4096`** (`Starboard` di `V = 0.5..1.0`, `Port` di `V = 0.0..0.5` ≈ **`103 px/m`**).
- **Normal Map 4K & Nacelle Stencil 1K:** sambungan panel aluminium, *rivet*, bezel jendela (`Strength = 0.25`), dan stensil merah **`DANGER / JET INTAKE`** *un-mirrored* di semua sisi mesin.
- **Kloning Armada Parkir Lion Air & Citilink:**
  - Tidak memakai aset mentah `B737_nologo.glb` lagi di v3 — melainkan **mengkloning `b737_garuda.glb`**, lalu menjalankan `o.material = o.material.clone()` dan mengganti `.map` dengan `lion_*.png` / `citilink_*.png` (`tex.flipY = false`, `tex.colorSpace = THREE.SRGBColorSpace`, `tex.anisotropy = maxAniso`).
- **Perbaikan Mesin Bulat (v3.1):** mengubah `cfm_cross_section` & 17 stasiun `prof` menjadi lingkaran murni (`r_z_bot == r_z_top == r_x`, radius maks `1,030 m`, ground clearance `0,43 m`).

![[attachments/b737_engine_closeup.png]]

---

## 4. Langkah 4 — GLSL Diagonal Cyan Scan-line Wipe & Wireframe Clay

Diambil langsung dari [juanda-airport/video/scene.js](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/scene.js) (`finalMat`, baris `130–148`):

```glsl
vec3 realCol = max(texture2D(tDiffuse, vUv).rgb, vec3(0.0));
vec3 clayCol = max(texture2D(tClay, vUv).rgb, vec3(0.0));
float scan = vUv.x * 0.86 + (1.0 - vUv.y) * 0.14;
// Kiri garis scan = Golden Morning Real, Kanan = Pastel Clay
float isClay = smoothstep(uWipe - 0.014, uWipe + 0.014, scan);
vec3 col = mix(realCol, clayCol, isClay) * uExposure;
if (uWipeActive > 0.5) {
  float dist = scan - uWipe;
  float core = exp(-pow(dist / 0.0038, 2.0));
  float halo = exp(-pow(dist / 0.022, 2.0));
  col += vec3(0.95, 1.0, 1.0) * core * 2.1;
  col += vec3(0.16, 0.84, 1.0) * halo * 0.68;
}
col = acesFilm(col);
```

- **Aksen Wireframe Clay:** pada kloning `terminal1_juanda.glb` dan `atc_tower_juanda.glb`, ditambahkan `THREE.LineSegments(new THREE.EdgesGeometry(obj.geometry, 28), wireMat)` sehingga detail rangka atap Joglo dan tower 63 m terlihat teknis sebelum tersapu *wipe* cyan (`7.50–8.85s`).

---

## 5. Langkah 5 — Fisika Takeoff Boeing 737-800 (`getAircraftState(t)`)

Semua gerakan pesawat, roda, bilah fan, dan angka HUD dihitung deterministik dari `t` (baris `1351–1387`):

- **Fase Ground Roll (`18.40s – 26.20s`, `rollDur = 7.8s`, $u \in [0, 1]$):**
  $$v(u) = 76.0 \cdot u^{0.85} \text{ m/s} \quad (\approx 148\text{ KT})$$
  $$s(u) = \frac{76.0 \cdot 7.8}{1.85} \cdot u^{1.85} \text{ m}, \quad z = 560.0 - s(u)$$
  - **`V1 • ROTATE` (`1.2s` terakhir sebelum liftoff):** sudut `pitch` naik mulus `0° → 9.8°` menggunakan `easeInOutCubic` tepat di poros **MLG (`Z = 0` pada model)**.
- **Fase Climb & Gear Retract (`26.20s – 32.00s`):**
  - `speedMs`: melesat `76.0 → 98.0 m/s` (`~190 KT`).
  - `climbSlope`: `14.5°`, `pitch`: `9.8° → 14.5°`.
  - `gearRetract`: aktif `t = 27.80s → 30.60s` (`Gear_Nose`, `Gear_Main_L/R` berputar masuk, lalu `GearDoors_Nose` menutup pada `>= 0.94`).
  - Roda berputar: `-wDist / NLG_RADIUS` (`0.34 m`) dan `-wDist / MLG_RADIUS` (`0.56 m`).

---

## 6. Langkah 6 — Menghidupkan Bandara Secara Deterministik (`updateWorld(t)`)

- **Traffic Boulevard (`10.8s`):** `12` mobil + `2` bus di jalur luar (`X = 270.2 / 275.2 / 280.2`) + `8` mobil di jalur *drop-off* (`X = 247.5 / 254.0`), memakai *wrap* modulo dengan posisi awal terhitung agar **6 mobil + 1 bus tepat melintas di bawah gantry & zebra cross pada `t = 10.8s`**.
- **Plaza AirNav (`15.6s`):** `2` tiang bendera `11 m` (Merah-Putih & logo AirNav) dengan animasi ombak **vertex sine wave** tiap frame, *Pos Satpam* + palang merah-putih, bundaran bunga *bougainvillea* + palem, `4` SUV dinas, dan `4` staf berseragam putih (`ATC_Controller`).
- **North Apron (`12.6s`, `13.9s`):** **kabel kuning GPU** (`THREE.TubeGeometry` sepanjang `CatmullRomCurve3`), *pushback tug + towbar*, *baggage train* berjalan, *marshaller* melambaikan stik oranye (`Math.sin(t * 5.2)`), serta *contact shadow disk* di bawah semua kaki/roda.
- **Efek Aviasi:** *heat shimmer cones* additive di belakang nosel CFM56 `(±4.75, 1.46, -1.6 → +5.4)`, *landing light lens flare sprites*, ***jet-blast handheld micro-shake*** pada Shot 8–9, dan subtitle radio **`TWR 118.3`** (`16.5s–19.6s`).
- **Lanskap Sidoarjo:** sawah organik berpetak (varian tergenang `roughness: 0.24`, `clearcoat: 0.45`, `envMapIntensity: 0.42` agar tidak silau putih), **palem & pohon ditempatkan tepat di garis *pematang***, 2 klaster kampung + masjid kecil, serta siluet gunung Penanggungan & Arjuno-Welirang.

---

## 7. Langkah 7 — Siklus Revisi & Verifikasi Final

1. **v1 (24s):** 720 frame → evaluasi user: masih sepi, kurang detail bangunan/orang/pohon/sawah, transisi terlalu cepat.
2. **v2 (32s Draft):** tambah `airport_life.glb`, *wipe* cyan di T1, render 16 PNG `--preview` → buat `draft_storyboard.html` (zoom lightbox).
3. **v3 (4K + Golden Morning):** rebuild B737 4K *Nature's Wing* resmi + *anisotropy 16x* + Golden Morning `06:30 WIB` + boulevard/AirNav/kampung/sawah → 16 PNG preview + 1 *micro-polish* → `draft_storyboard_v3.html`.
4. **v3.1 (Final MP4):** fix mesin CFM56 bulat murni + upgrade `audio.wav` ke **`32.000s` exact** → render penuh **960 frame (`1284.2s`, `23,62 MB`)** → lolos `ffprobe` & inspeksi 6 frame hasil encode!

![[attachments/draft_sheet_v3_1.png]]

![[attachments/mp4_verify_strip_v3.png]]
