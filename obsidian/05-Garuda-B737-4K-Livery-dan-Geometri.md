---
title: Garuda Indonesia B737-800 (4K Livery Resmi & Fix Mesin Bulat)
tags:
  - juanda
  - livery
  - blender
  - aircraft
created: 2026-12-22
---

# 05 — Hero Garuda Indonesia Boeing 737-800 (`PK-GNI`) — 4K Livery & Geometri

Dokumen ini menjelaskan iterasi peningkatan **kualitas livery 4K resmi**, koreksi bentuk hidung Boeing 737-800, tekstur armada parkir **Lion Air & Citilink**, serta **perbaikan mesin CFM56 bulat penuh**.

Kembali ke [[Home]] · Skrip: [build_b737_garuda.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_b737_garuda.py) · Output: [b737_garuda.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/b737_garuda.glb).

---

## 1. Diagnosis Masalah Livery Lama (v1 / v2)

Setelah dibandingkan langsung dengan foto asli Garuda B737-800 (`06_Garuda_B738.jpg`):
1. **Konsep Ekor Salah:** versi lama menempelkan burung putih kecil di puncak ekor + garis lurus melintang, padahal livery asli **Nature's Wing** menggunakan **5 helai sayap melengkung raksasa** penuh di seluruh sirip ekor & menyapu ke perut belakang tanpa burung kecil di puncak.
2. **Emblem & Wordmark Kurang Presisi:** burung hasil gambar Bézier bebas terlalu bulat; registrasi `PK-GNI` terlalu ke belakang (seharusnya di atas jendela belakang sebelum pangkal sirip).
3. **Resolusi & Filtering Blur:** bodi `2048×2048` dibagi dua sisi hanya memberi **`~51 px/m`**, ditambah tekstur `.glb` di Three.js masih memakai **`anisotropy = 1`** default (bikin tulisan buram di sudut miring).
4. **Hidung & Mesin:** hidung awal agak membulat/tinggi (mirip Embraer), dan mesin CFM56 *flat-bottom* terlihat "metot" pada close-up `21.8s`.

---

## 2. Solusi Upgrade v3: 4K HD *Nature's Wing* Resmi

- **Logo Vektor Resmi Wikimedia Commons:** mengunduh `Garuda_Indonesia_Logo.svg`, `Garuda_Indonesia_wordmark_logo.svg`, `SkyTeam_logo.svg`, `Lion_Air.svg`, dan `Citilink_Logo.svg` ke [`references/liveries/`](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/liveries), lalu merasterisasi transparan beresolusi tinggi via Chrome headless.
- **9 Tekstur Ter-pack dalam `b737_garuda.glb` (`6,63 MB`):**
  - `garuda_fuselage_bc` (**`4096×4096`** — 2048 px per sisi ≈ **`103 px/m`**)
  - `garuda_fuselage_norm` (**`4096×4096`** OpenGL normal map panel/rivet/bezel jendela, `Strength=0.25`)
  - `garuda_fuselage_orm` (`2048×2048`)
  - `garuda_tail_bc` (**`4096×4096`** 5 helai *Nature's Wing* gradasi `#002561` → `#004E9A` → `#0082C8` → `#009DA8` → `#2BC0CE`, **tanpa** burung putih kecil di puncak!)
  - `garuda_tail_orm` (`1024×1024`)
  - `garuda_winglet_bc` (`2048×2048`), `garuda_winglet_orm` (`512×512`)
  - `garuda_nacelle_bc` (`1024×1024`, stensil **`DANGER / JET INTAKE`** merah *un-mirrored* di semua sisi mesin!)
  - `garuda_spinner_bc` (`512×512`, spiral putih-hitam CFM56)
- **Detail Otentik:** emblem menghadap ke hidung di sisi kiri & kanan, bendera Merah-Putih, lencana **SkyTeam**, **`BOEING 737-800`**, **`PK-GNI`**, panah merah *overwing exit*, dan 32 jendela oval bervariasi *shade*.
- **Koreksi Hidung Lancip B737-800:** radome diturunkan (`z_mid = 2,66 m`) & dahi dirampingkan sehingga kaca kokpit 6 panel berbentuk "V" khas B737-800 tampil tegas.
- **Paket Armada Parkir 2K** ([`models/liveries/`](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/liveries)): UV identik dengan `b737_garuda.glb` sehingga kloning di Three.js langsung presisi:
  - **Lion Air (`PK-LKP`):** `lion_fuselage_bc.png`, `lion_tail_bc.png`, `lion_winglet_bc.png`
  - **Citilink (`PK-GQL`):** `citilink_fuselage_bc.png`, `citilink_tail_bc.png`, `citilink_winglet_bc.png`

![[attachments/b737_side.png]]

---

## 3. Perbaikan Mesin CFM56 Bulat Penuh (v3.1)

Atas feedback langsung dari close-up `21.8s` (*"metot bro ini mesin pesawatnya buat jadi bulat layaknya pesawat"*), fungsi `cfm_cross_section` dan 17 stasiun `prof` di `build_engines()` diubah dari kontur *flat-bottom super-ellipse* menjadi **lingkaran simetris murni**:

```python
def cfm_cross_section(theta, r_x, r_z_top, r_z_bot, flatten=0.0):
    """Smooth true circular turbofan nacelle contour (zero flat-bottom dent)."""
    return math.sin(theta) * r_x, math.cos(theta) * r_z_top
```

- Semua stasiun menggunakan `r_z_bot == r_z_top == r_x`.
- Radius luar maksimum: **`1,030 m`** → `Engine_Nacelles z = [0.4300, 2.6800]` (ground clearance bersih **`0,43 m`**!).
- Tetap mempertahankan **64 segmen keliling**, bibir *intake* krom mengkilap, **24 bilah titanium**, dan spinner spiral.

![[attachments/b737_front.png]]

![[attachments/b737_engine_closeup.png]]

---

## 4. Statistik Geometri & Pemetaan Koordinat (`Blender Z-up → Three.js Y-up`)

- **Total Triangles:** **`81.978`** (16 node, 20 material, 9 gambar ter-pack)
- **Bounding Box:**
  - `X` (Lebar sayap): `[-17.8920, 17.8920]` → **`35,7841 m`** *(target 35,79 m)*
  - `Y` (Panjang): `[-20.5100, 18.9589]` → **`39,4689 m`** *(target 39,47 m)*
  - `Z` (Tinggi): **`[0.0000, 12.5500]`** → **`12,5500 m`** *(kontak roda `Wheels_Nose`, `Wheels_MLG_L/R` presisi `Z = 0,0000 m`)*

| Titik Penting | Blender `(X, Y, Z)` | Three.js `(X, Z, -Y)` |
| :--- | :---: | :---: |
| `Engine_R_Exhaust_Lip` | `(4.75, 2.02, 1.46)` | `(4.75, 1.46, -2.02)` |
| `Engine_R_Exhaust_Plug` | `(4.75, 1.26, 1.46)` | `(4.75, 1.46, -1.26)` |
| `Gear_Nose_Pivot` | `(0.0, 13.06, 1.85)` | `(0.0, 1.85, -13.06)` |
| `Gear_Nose_Axle` | `(0.0, 13.06, 0.34)` | `(0.0, 0.34, -13.06)` |
| `Light_Landing_Nose_L / R` | `(±0.065, 13.265, 1.03)` | `(±0.065, 1.03, -13.265)` |
| `Light_Landing_Wing_L / R` | `(±2.40, 5.36, 2.16)` | `(±2.40, 2.16, -5.36)` |

Lanjut ke: [[06-Scene-ThreeJS-Audio-dan-Evolusi-v1-v3]].
