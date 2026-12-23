---
title: Breakdown Clay, MatCap, Pastel/Mint Part-ID & Multi-Pass Wipe CGI
tags: [cgi, clay, breakdown, matcap, zebra, blender, threejs]
created: 2026-12-24
---

# 21 — Breakdown Clay, MatCap & Pass CGI (Blender 5.2 + Three.js r178)

Catatan ini membahas **tampilan "clay-clay / hijau-hijau / warna-warni"** yang sering kamu lihat di reel CGI & *modeling breakdown* (bukan *green screen* syuting!), lengkap dengan 2 tool siap pakai untuk **Blender 5.2.1 LTS** dan **Three.js r178** di [`3d-studio-lab`](file:///C:/Mirza%20Personal/3d-studio-lab).

Kembali ke [[Home]] · Alur CGI & VFX umum: [[19-Alur-Produksi-CGI-VFX-Blender-ThreeJS]] · Playbook v2: [[18-Playbook-Prompt-dan-Pipeline-v2]]

---

## Arti Setiap Warna / Pass CGI ("Yang Clay-Clay & Hijau-Hijau Itu")

Di video breakdown CGI (seperti **Video 1 GT3 RS** Step 05–06 dan **Video 5 Roma** Step 03), tiap warna punya fungsi teknis khusus:

| Pass Breakdown | Tampilan Visual | Gunanya dalam Produksi CGI |
| :--- | :--- | :--- |
| **1. Wireframe-on-Shaded** | Garis jaring cyan/putih di atas bodi gelap | Mengecek topologi *quad*, kepadatan mesh, dan menangkap *ngon soup* bekas *Boolean*. |
| **2. Zebra Reflection** | Pita hitam-putih mengalir di permukaan | Mengecek **kelancaran kurva Class-A (G2/G3)** sebelum panel bodi dipotong. |
| **3. Grey Clay + AO / Cavity** | Abu-abu *matte* dengan bayangan cekungan gelap | Menilai **siluet, proporsi, bevel, & *panel gap*** tanpa tertipu tekstur/cat/kabut. |
| **4. Random Pastel / Mint-Green Part-ID Clay** | Tiap panel/komponen punya warna pastel atau hijau mint berbeda (*Workbench Random* / *Cryptomatte*) | Membuktikan **tiap part sudah terpisah rapi** (kap, fender, pintu, jok, kaca, roda), bukan satu bongkahan lengket! Di tampilan **Exploded**, bagian ikut diurai ke luar. |
| **5. MatCap Sculpt Clay** | Warna tanah liat hangat/abu-abu dengan *rim highlight* bola normal | Mengevaluasi lekukan pahatan organik & transisi permukaan dengan sangat cepat. |
| **6. Final PBR & Diagonal Wipe** | Cat *clearcoat*, kaca, karbon, karet disapu melintasi semua pass | Presentasi/QA menyeluruh bahwa bentuk, part, dan material menyatu presisi dari kamera yang sama. |

> [!TIP] Beda dengan *Green Screen* ("Ijo-Ijo")
> - **Green Screen** dipakai saat **syuting video nyata** untuk menghapus latar belakang (`vfx_compositor.py` / `three_greenscreen_stage/`).
> - **Hijau Mint / Pastel Clay** adalah **render 3D diagnostik (Object-ID / Workbench Random Clay)** untuk membedakan bagian model 3D, mengecek *height map*/seleksi bangunan (seperti hijau mint pada Video 5 Roma), atau memamerkan *exploded assembly* (seperti Video 1 GT3 RS).

---

## Bukti Render Asli dari Mesin Ini (`references/ferrari.glb`)

### A. Blender 5.2.1 LTS — 6-Pass Breakdown + Exploded Assembly
![[attachments/cgi-breakdown/blender_5pass_breakdown_ferrari.jpg]]

### B. Three.js r178 — Real-Time 5-Band Wipe & Exploded Mint-Green Clay
![[attachments/cgi-breakdown/threejs_cgi_breakdown_stage.jpg]]

---

## Cara Menjalankan 2 Tool Breakdown Baru (PowerShell 5.1)

### 1. Headless Blender 5.2 Multi-Pass Breakdown + Wipe
```powershell
# Palet pastel (gaya Video 1 GT3 RS) + exploded + 5-band diagonal wipe
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Mirza Personal\3d-studio-lab\tools\blender_cgi_breakdown.py' -- 'C:\Mirza Personal\3d-studio-lab\references\ferrari.glb' 'C:\tmp\bd_pastel' --res 1280x720 --explode 0.35 --palette pastel

# Palet hijau mint monokrom (gaya clay mint / seleksi objek)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Mirza Personal\3d-studio-lab\tools\blender_cgi_breakdown.py' -- 'C:\Mirza Personal\3d-studio-lab\models\skyline_r34\skyline_r34.glb' 'C:\tmp\bd_mint' --res 1280x720 --explode 0.30 --palette mint
```
Output di `<output_dir>`:
- `01_wireframe.png` · `02_zebra.png` · `03_clay_ao.png` · `04_pastel_part_clay.png` · `04b_pastel_exploded.png` · `05_final_pbr.png` · `06_breakdown_wipe.png`

### 2. Interactive Three.js r178 CGI Breakdown Studio
```powershell
python -m http.server 8089 --directory 'C:\Mirza Personal\3d-studio-lab'
# Lalu buka di browser: http://localhost:8089/tools/cgi_breakdown_stage/index.html
```
Fitur di [index.html](file:///C:/Mirza%20Personal/3d-studio-lab/tools/cgi_breakdown_stage/index.html) / [breakdown.js](file:///C:/Mirza%20Personal/3d-studio-lab/tools/cgi_breakdown_stage/breakdown.js):
- **3 mode tampilan:** `5-Band Full Breakdown Wipe`, `2-Layer Interactive Wipe` (bebas pilih kiri/kanan), dan `Single Layer Inspect`.
- **7 pass real-time:** `Wireframe`, `Zebra`, `Grey Clay`, `Pastel Part-ID`, `Mint-Green Clay`, `MatCap Sculpt`, `Final PBR`.
- **Explode Parts (`0–100%`)** dihitung dari pusat *world bounding-box* tiap sub-mesh (tetap mekar rapi walau origin mesh di `.glb` semuanya `(0,0,0)`!).
- **Auto-Animate Reel** (turntable + wipe + explode otomatis), ganti aset (`Ferrari 458`, `Skyline R34`, `WALL-E`, `Red Bull RB20`), preset kamera `[1–4]`, `[H]` sembunyikan HUD, dan hook deterministik `window.seek(t)`.
