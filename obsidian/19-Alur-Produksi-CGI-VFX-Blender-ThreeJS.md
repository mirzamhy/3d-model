---
title: Alur Produksi CGI, Animasi 3D & VFX (Blender 5.2 + Three.js r178)
tags: [cgi, vfx, blender, threejs, animasi, greenscreen, pipeline]
created: 2026-12-24
---

# 19 — Alur Produksi CGI, Animasi 3D & VFX (Blender 5.2 + Three.js r178)

Panduan operasional lengkap cara membangun **Full CGI, Animasi 3D, Multi-Pass AOV / Shadow Catcher, dan VFX *Green Screen* ("ijo-ijo")** langsung memakai dua senjata utama [`3d-studio-lab`](file:///C:/Mirza%20Personal/3d-studio-lab): **Blender 5.2.1 LTS (Cycles HIP GPU + Compositor)** dan **Three.js r178 (WebGL2 real-time)**.

Kembali ke [[Home]] · SOP dasar: [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]] · Playbook v2: [[18-Playbook-Prompt-dan-Pipeline-v2]] · Breakdown Clay/MatCap/Part-ID: [[21-Breakdown-Clay-MatCap-dan-Pass-CGI]]

---

## Peta Alur Produksi 10 Tahap (Blender + Three.js)

```mermaid
flowchart TD
    S1["1. Previs & Blocking (kamera, durasi, ritme)"] --> S2["2. Modeling / Sculpt / Procedural GIS"]
    S2 --> S3["3. UV Unwrapping & PBR Lookdev (AgX)"]
    S3 --> S4["4. Rigging (Armature / IK-FK / Pivot / Shape Keys)"]
    S4 --> S5["5. Animasi / Mocap (Keyframe / BVH / window.seek)"]
    S5 --> S6["6. Simulasi FX (Cloth / Particles / Rigid Body)"]
    S6 --> S7{"Jalur Output?"}
    S7 -->|"Offline Photoreal / VFX"| S8["7A. Blender Cycles HIP (Shadow Catcher + AOV Passes)"]
    S7 -->|"Real-Time / Interaktif / Web"| S9["7B. Ekspor .GLB -> Three.js r178 (ShadowMaterial + GLSL)"]
    S8 --> S10["8A. Compositing (Keying, Despill, Light-Wrap, Glare)"]
    S9 --> S11["8B. Live Green-Screen Stage / CDP -> FFmpeg MP4"]
    S10 --> S12["9. Color Grading (AgX) + Audio 48 kHz + Verifikasi"]
    S11 --> S12
```

---

## Bukti Render Nyata dari Mesin Ini

### A. Blender 5.2 — Cycles HIP Multi-Pass & Green-Screen Compositor
- Baris atas: `ferrari.glb` dirender dengan **Cycles (`HIP: AMD Radeon 780M Graphics`)**, `Shadow Catcher` transparan (`beauty_rgba.png`), pass `Ambient Occlusion`, `Mist / Z-Depth`, dan komposit akhir di atas latar sunset (`comp_over_bg.png`).
- Baris bawah: Alur *green screen* ("ijo-ijo") headless memakai `CompositorNodeKeying` → `CompositorNodeColorSpill` (hapus pantulan hijau di tepi helm/jaket) → **Light-Wrap** → `AlphaOver` → `Bloom`. *(Catatan VFX nyata: 4 tanda `X` putih-hitam sengaja terlihat di hasil akhir untuk menunjukkan kenapa di studio diperlukan **Garbage Matte** guna memangkas sudut dan *tracking marker*!)*

![[attachments/cgi-vfx/blender_vfx_multipass_keying.jpg]]

### B. Three.js r178 — Real-Time Green-Screen & Virtual Production Stage
Perbandingan langsung **kiri (*Raw Green Screen "Ijo-Ijo"*)** vs **kanan (*GLSL YCbCr Keying + Despill + Light-Wrap + ShadowMaterial*)** di samping `ferrari.glb` real-time di browser.

![[attachments/cgi-vfx/threejs_greenscreen_stage.jpg]]

---

## Matriks Keputusan: Kapan Pakai Blender vs Three.js?

| Kebutuhan | Blender 5.2 (`Cycles HIP` / `EEVEE`) | Three.js r178 (`WebGL2`) |
| :--- | :--- | :--- |
| **Fotorealisme & pantulan optik kaca/logam** | **Unggul** (Cycles path tracing + shadow catcher sejati) | Terbatas (butuh PMREM/IBL & planar reflector) |
| **Compositing *green screen* offline & AOV** | **Unggul** (`CompositorNodeKeying`, `ColorSpill`, EXR/PNG pass) | Cukup untuk *live preview* / *virtual production* |
| **Simulasi berat (Cloth, Fluid, Rigid Body)** | **Unggul** (bake ke `.abc` / keyframe / vertex cache) | Hanya partikel ringan & fisika sederhana |
| **Interaktivitas browser & kota OSM 50k+ gedung** | Tidak interaktif | **Unggul** (`OrbitControls`, `WASD`, LOD, dynamic DPR) |
| **Render video cepat 30/60 fps deterministik** | Lambat per frame di Cycles (cepat di EEVEE) | **Cepat** (`window.seek(t)` → Chrome CDP → FFmpeg) |

---

## Inti Ilmu Tiap Tahap (Resep Praktis)

### 1. Modeling, UV & Lookdev (`Blender 5.2`)
- **Hard-surface hero (mobil/robot/pesawat):** ikuti alur **8 tahap Class-A** di [[18-Playbook-Prompt-dan-Pipeline-v2]] (*Measure → Feature Curves → Sparse Quad Cage → SubD + Zebra → Cut Panels → Hollow Vents + Internals → Assemble → PBR*).
- **PBR Socket:** pastikan *Base Color*, *Roughness*, *Metallic*, *Normal*, dan *Coat Weight* terpasang di Blender sebelum ekspor `.glb` (jangan mengandalkan override JS).

### 2. Rigging, Animasi & Mocap (`Blender → Three.js`)
- **Rigging mekanis (pola `walle_rig.js`):** pisahkan sendi sebagai *parented empty* / bone (`Body_Pivot`, `Neck_Yaw`, `Arm_L_Shoulder`, `Wheel_FL/FR/RL/RR`).
- **Rigging karakter:** gunakan `Armature` + **IK/FK** + *shape keys* untuk pose/ekspresi (contoh kapsul + *voxel remesh* di `dan-cooper/blender/film_v2.py`).
- **Animasi & Mocap:**
  - Di Blender: atur *Graph Editor* (prinsip *weight*, *anticipation*, *follow-through*).
  - Di Three.js: muat mocap `.bvh` dengan `BVHLoader` atau klip `.glb` via `AnimationMixer` dan **selalu** panggil `mixer.setTime(t)` (deterministik, jangan `update(delta)`!).

### 3. Simulasi FX (*Bake* ke Three.js atau Render di Blender)
- **Cloth** (jubah/bendera): simulasi *quad mesh* beresolusi cukup di Blender, lalu *bake* atau render langsung.
- **Hujan / Debu / Percikan:** di Blender pakai *Particles/Volumetrics*; di Three.js pakai `InstancedMesh` toroidal (`uTimeScale = 0` untuk *freeze-frame*).

### 4. Shadow Catcher & Multi-Pass AOV (`tools/cgi_multipass_render.py`)
- Di lokasi syuting asli: potret **HDRI 360°** agar pantulan di bodi mobil 3D sesuai langit nyata.
- Di Cycles: aktifkan **`floor.is_shadow_catcher = True`** dan **`scene.render.film_transparent = True`** sehingga hanya objek 3D + bayangannya yang punya alpha.
- Pisahkan pass (`Image`, `Ambient Occlusion`, `Mist / Z-Depth`, `Diffuse/Glossy Direct`, `Emission`) supaya warna, kabut, dan glow bisa disetel ulang tanpa render ulang 3D.

### 5. Ilmu VFX "Ijo-Ijo" (*Green Screen* + *Camera Tracking*)
1. **Syuting:** lampu ke kain hijau **harus rata** (hindari vignette gelap), subjek beri jarak **≥ 2 m** dari kain (kurangi pantulan hijau), tempel marker **`X`** untuk *tracking*.
2. **Camera Tracking (*Matchmoving*):** di Blender Movie Clip Editor, lacak minimal 8 titik parallax lalu jalankan `bpy.ops.clip.solve_camera()` agar kamera 3D ikut bergoyang persis seperti kamera HP/cinema.
3. **Keying:** hapus warna hijau (*Chroma Key*) — di Blender pakai `CompositorNodeKeying`, di Three.js pakai **YCbCr distance + color difference dalam ruang sRGB** (bukan linear!).
4. **Garbage Matte:** potong pinggiran studio & tanda `X` tracking dengan masker poligon (alasan tanda `X` tetap muncul di demo mentah).
5. **Despill:** tekan kelebihan kanal hijau (`G`) di pipi/baju/tepi helm agar tidak tampak "nyala hijau" (`CompositorNodeColorSpill` atau `min(g, avg(r,b))` di GLSL).
6. **Light-Wrap & Matching:** bungkus tepi siluet subjek dengan cahaya latar yang di-blur (`Light Wrap`), lalu samakan *black level*, *grain*, *lens distortion*, dan *motion blur*.

---

## Catatan Kritis Breaking Change Blender 5.2 Compositor API

Sudah diverifikasi langsung di **Blender 5.2.1 LTS** mesin ini:

| API Lama (Blender ≤4.x) | **API Wajib Blender 5.2.1 LTS** |
| :--- | :--- |
| `scene.node_tree` | `scene.compositing_node_group = bpy.data.node_groups.new(..., 'CompositorNodeTree')` |
| `CompositorNodeComposite` | `NodeGroupOutput` + `ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')` |
| `CompositorNodeMixRGB` | `ShaderNodeMix` (`data_type='RGBA'`, `blend_type='ADD'` / dsb.) |
| `OutputFile.file_slots` / `base_path` | `of.format.media_type = 'IMAGE'` **sebelum** `file_format = 'PNG'`, lalu `of.directory`, `of.file_name`, `of.file_output_items.new('RGBA', '<nama>')` |
| Socket Render Layers `'AO'` | Nama aktual di Blender 5.2: **`'Ambient Occlusion'`** |
| Cycles GPU AMD Radeon 780M | Aktifkan **hanya** `d.type == 'HIP'` (jangan campur ZLUDA `CUDA`/`CPU`) |

> [!WARNING] Trap Linear vs sRGB pada Green-Screen GLSL Three.js
> Di Three.js r178, `CanvasTexture` (`SRGBColorSpace`) dan `new THREE.Color('#14c72a')` masuk ke shader dalam **ruang linear**. Menghitung jarak YCbCr langsung di ruang linear membuat pakaian gelap ikut terpotong! Selalu konversi balik ke sRGB (`pow(c, 1/2.2)`) sebelum menghitung *chroma distance* + *green excess*.

---

## Cara Menjalankan 3 Tool CGI/VFX Baru (PowerShell 5.1)

### 1. Cycles HIP Multi-Pass + Shadow Catcher
```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Mirza Personal\3d-studio-lab\tools\cgi_multipass_render.py' -- 'C:\Mirza Personal\3d-studio-lab\references\ferrari.glb' 'C:\tmp\multipass' --samples 24 --res 960x540
```
*(Opsional: tambahkan `--bg path\ke\foto_plate.jpg` untuk menggabungkan objek 3D ke foto lokasi aslimu, atau `--engine EEVEE` untuk preview super cepat.)*

### 2. Blender Green-Screen Keying + Despill + Light-Wrap
```powershell
# Mode demo otomatis (bikin plate green screen + background twilight sendiri)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Mirza Personal\3d-studio-lab\tools\vfx_compositor.py' -- --demo --out 'C:\tmp\keying'

# Mode custom (pakai rekaman/foto green screen kamu sendiri)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Mirza Personal\3d-studio-lab\tools\vfx_compositor.py' -- --fg 'C:\path\hijau.png' --bg 'C:\path\latar.png' --out 'C:\tmp\keying_custom'
```

### 3. Live Three.js Virtual Production & Green-Screen Stage
```powershell
python -m http.server 8088 --directory 'C:\Mirza Personal\3d-studio-lab'
# Lalu buka di browser: http://localhost:8088/tools/three_greenscreen_stage/index.html
```
Kontrol: toggle *Raw Green Screen ("Ijo-Ijo")* vs *Keyed CGI Composite*, slider `Similarity / Smoothness / Despill / Light Wrap`, pilih aset `.glb` (`Ferrari 458`, `Skyline R34`, `WALL-E`, `Red Bull RB20`), muat video/gambar sendiri atau *live webcam*, `[1–3]` preset kamera, `[H]` sembunyikan HUD.
