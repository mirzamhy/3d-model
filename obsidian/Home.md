---
title: 3D Studio Lab — Home (MOC)
tags:
  - moc
  - 3d-studio
  - juanda
  - skyline
created: 2026-12-22
status: completed
---

# 3D Studio Lab — Home (Map of Content)

Vault Obsidian khusus ini mendokumentasikan **seluruh proses riset, pemodelan 3D prosedural, tekstur 4K PBR, audio prosedural, hingga render video MP4 100% lokal** di workspace [`3d-studio-lab`](file:///C:/Mirza%20Personal/3d-studio-lab).

> [!SUCCESS] Status Proyek Final
> **2 video final 9:16** sudah selesai dirender & diverifikasi lewat `ffprobe` serta inspeksi visual frame hasil encode H.264 + AAC 48 kHz stereo:
> 1. **Nissan Skyline GT-R R34** (`20.000s`, 600 frame, `16,95 MB`)
> 2. **Bandara Internasional Juanda `WARR / SUB` v3 — 4K Livery** (`32.000s`, 960 frame, `31,01 MB`)

![[attachments/mp4_verify_strip_v3.png]]

---

## Perbandingan Video Final

| Atribut | Skyline GT-R R34 Reel | Bandara Juanda (`WARR / SUB`) v3 Reel |
| :--- | :--- | :--- |
| **File Video** | [skyline_r34_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/skyline_r34_reel.mp4) | [juanda_takeoff_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/juanda_takeoff_reel.mp4) |
| **Resolusi / FPS** | `720×1280` (9:16) @ `30 fps` | `720×1280` (9:16) @ `30 fps` |
| **Total Frame / Durasi** | `600` frame / `20.000s` | `960` frame / `32.000s` |
| **Ukuran / Bitrate** | `16,95 MB` (`~7,11 Mbps`) | `31,01 MB` (`~8,13 Mbps`) |
| **Audio** | AAC `48 kHz` stereo, 126 BPM + hujan + RB26 | AAC `48 kHz` stereo, 120 BPM + VHF `TWR 118.3` + CFM56 |
| **Transisi Visual** | Cut *beat drop* `7.60s` (Clay → Hutan Hujan Basah) | *Scan-line wipe* cyan `7.50–8.85s` (Wireframe Clay → Pagi Emas `06:30 WIB`) |
| **Kredit Intro** | `Blender → Three.js` | `Claude + Blender` (dicoret) → `Gemini Neon + Three.js` |
| **Engine Render** | Three.js WebGL2 + Headless Chrome CDP + FFmpeg | Three.js WebGL2 + Headless Chrome CDP + FFmpeg |

---

## Ringkasan Arsitektur Pipeline

```mermaid
flowchart LR
    A["Riset GIS, Satelit & Paper"] --> B["Python bpy (Blender 5.2)"]
    B --> C["Aset .GLB + Tekstur 4K PBR"]
    C --> D["Three.js WebGL2 Dual-Scene"]
    D --> E["window.seek(t) Deterministik"]
    E --> F["Headless Chrome CDP PNG/JPEG"]
    G["Python DSP audio.wav (48 kHz)"] --> H["FFmpeg H.264 + AAC MP4"]
    F --> H
```

---

## Peta Navigasi Vault

### Peta Visual
- [[Pipeline-3D-Video.canvas|Canvas Interaktif: Arsitektur Pipeline 3D-to-Video]]

### Alur Kerja & Bedah Teknis Step-by-Step (SOP)
- [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]] — **SOP lengkap 7 tahap** cara membuat video 3D prosedural dari nol sampai verifikasi MP4.
- [[10-Bedah-Recreate-Video-Contoh-Skyline-R34]] — Bedah detail cara recreate video contoh IG (`wrapZ`, `WetRoadShader` 9-tap, 3 *sub-sample*, 13 shot kamera *camera-locked*).
- [[11-Bedah-Recreate-Video-Bandara-Juanda]] — Bedah detail cara bangun video Bandara Juanda v3 (Web Mercator + OSM `+9.26°`, tabel koordinat, GLSL *cyan wipe*, fisika takeoff B737-800, animasi hidup deterministik).
- [[18-Playbook-Prompt-dan-Pipeline-v2]] — **Playbook v2** (Class-A 8 tahap, template prompt 4 lapis, audit hyper-detail 7 standar, dan arsitektur Dual-Mode OSM City). Agent docs: [AGENTS.md](file:///C:/Mirza%20Personal/3d-studio-lab/AGENTS.md) · [SKILL.md](file:///C:/Mirza%20Personal/3d-studio-lab/.claude/skills/3d-studio-pipeline/SKILL.md).
- [[19-Alur-Produksi-CGI-VFX-Blender-ThreeJS]] — **Pipeline CGI, Animasi & VFX ("ijo-ijo")** Blender 5.2 + Three.js r178: [cgi_multipass_render.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/cgi_multipass_render.py) · [vfx_compositor.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/vfx_compositor.py) · [three_greenscreen_stage](file:///C:/Mirza%20Personal/3d-studio-lab/tools/three_greenscreen_stage/index.html).
- [[21-Breakdown-Clay-MatCap-dan-Pass-CGI]] — **Breakdown Clay, MatCap, Pastel/Mint Part-ID & Explode** Blender 5.2 + Three.js r178: [blender_cgi_breakdown.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/blender_cgi_breakdown.py) · [cgi_breakdown_stage](file:///C:/Mirza%20Personal/3d-studio-lab/tools/cgi_breakdown_stage/index.html).
- **Produk Open-Source Siap Deploy (`clay2final`, MIT):** [README.md](file:///C:/Mirza%20Personal/3d-studio-lab/README.md) · [LICENSE](file:///C:/Mirza%20Personal/3d-studio-lab/LICENSE) · [cli/clay2final.mjs](file:///C:/Mirza%20Personal/3d-studio-lab/cli/clay2final.mjs) · [studio/](file:///C:/Mirza%20Personal/3d-studio-lab/studio/index.html).
- [[22-Katalog-Model-3D-dan-Manajemen-Proyek]] — **Katalog Model 3D otomatis, standar folder proyek (`reference/model/video/frame`), dan audit retensi penyimpanan (`clean` / `catalog`)**.
- [[20-Film-Dan-Cooper]] — film dokumenter 65 detik Dan Cooper (Blender EEVEE): berkas, cara render ulang, dan pelajarannya.

### Catatan Utama
1. [[00-Log-Aktivitas-Lengkap]] — Daftar kronologis semua pekerjaan dari Fase 0 hingga render final v3 + daftar file & ukuran eksak.
2. [[01-Arsitektur-Pipeline-3D-Video]] — Cara kerja pipeline `bpy` → `.glb` → Three.js → CDP → FFmpeg → `audio.wav`.
3. [[02-Riset-Paper-Repo-dan-Data-GIS]] — Paper ilmiah 2023–2026, repo open-source, metode satelit Esri `z=15/17/19`, OSM 1.311 elemen, ICAO Annex 14, & koreksi `Gedung Radar`.
4. [[03-Proyek-Skyline-R34-dan-WALLE]] — Model prosedural `skyline_r34.glb`, `walle.glb`, shader aspal basah `Reflector`, & video 20 detik.
5. [[04-Proyek-Bandara-Juanda-3D-Assets]] — Swarm 4 sub-agent & breakdown 10 aset `.glb` Bandara Juanda (T1, T2, ATC AirNav 63 m, Radar, SMR, Landmarks, GSE, Life).
6. [[05-Garuda-B737-4K-Livery-dan-Geometri]] — Deep-dive livery resmi 4K *Nature's Wing*, logo vektor Wikimedia, normal map 4K, stensil CFM56, Lion Air & Citilink 2K, dan fix mesin bulat.
7. [[06-Scene-ThreeJS-Audio-dan-Evolusi-v1-v3]] — Evolusi Juanda v1 (24s) → v2 (32s Draft HTML) → v3 (Golden Morning + Living Airport), timeline 11 shot, & desain audio 32s.
8. [[07-Pelajaran-Teknis-dan-Troubleshooting]] — Playbook 13 masalah & solusi penting (`flipY`, `anisotropy 16x`, sumbu glTF, `clearcoat` sawah, bloom HDR, kontras CSS, dll).
9. [[08-Panduan-Reproduksi-dan-Perintah]] — Perintah PowerShell 5.1 siap pakai untuk rebuild model, audio, preview PNG, storyboard HTML, dan render MP4.
10. [[12-Proyek-F1-Red-Bull-RB20]] — Model F1 RB20 prosedural, pencocokan kamera dengan foto, livery, dan viewer Three.js (reel belum dibuat).
11. [[13-Proyek-The-Final-Lap]] — reel 36 detik duel lap terakhir Abu Dhabi 2021 (folder `final-lap/`)
12. [[14-Riset-Gaya-Sisi-Lain]] — riset gaya dokumenter diorama 3D
13. [[15-Galeri-Gaya-3D]] — 14 gaya 3D dengan contoh gambar dari model sendiri
14. [[16-Papan-Referensi]] — tempat foto acuan per model dan contoh gaya
15. [[17-Bedah-5-Video-Referensi-3D-AI]] — bedah detail 5 video referensi (GT3 RS Opus 5.5 vs 5.6, Desert Nomad prompt diff, Koenigsegg One:1 1v1, Jakarta 3D OSM, Rome/Florence walkable city)
16. [[18-Playbook-Prompt-dan-Pipeline-v2]] — playbook terapan prompt engineering, pipeline mobil Class-A, audit mikro, dan arsitektur kota 3D dual-mode
17. [[19-Alur-Produksi-CGI-VFX-Blender-ThreeJS]] — alur produksi CGI, animasi, shadow catcher multi-pass Cycles HIP, dan compositing *green screen* ("ijo-ijo") Blender 5.2 + Three.js r178
18. [[21-Breakdown-Clay-MatCap-dan-Pass-CGI]] — pass *clay*, *MatCap*, *pastel/mint-green part-ID*, *exploded assembly*, dan *5-band diagonal wipe* di Blender 5.2 + Three.js r178
19. [[22-Katalog-Model-3D-dan-Manajemen-Proyek]] — katalog otomatis seluruh model `.glb`, standar pemfolderan proyek (`reference/model/video/frame`), kebijakan retensi 3-tier, dan integrasi `clay2final catalog` / `clean`
20. [[23-Aset-Kota-dan-Miniatur]] — 101 objek kota dalam tiga tingkat bentuk, hasil uji gerak, dan pelajarannya; videonya di [[Proyek-kota-miniatur]]
21. [[24-Alur-Kerja-Kendaraan-Detail]] — alur kerja Vario 160 v3 dari foto sampai GLB, uji, dan pelajarannya untuk motor berikutnya
22. [[25-Proyek-UNAIR-Kampus-C]] — masterplan 61,3 Ha UNAIR Kampus C (MERR-C), 5 gedung detail hero (Rektorat, Masjid Ulul 'Azmi, GKB NANO, Gedung NANI, ACC), dan QA checklist 4-gate
23. [[26-Cara-Membuat-Hewan-Kuda-dan-Beruang]] — cara membuat kuda dan beruang dari kode: anatomi, sendi, bobot kulit, data gerak asli, versi ringan, dan ujinya
24. [[27-Panduan-Kendaraan-untuk-Gemini]] — alur kendaraan Claude per tahap, syarat lolos, dan perintah siap tempel untuk Gemini
25. [[Proyek-Costume-Party-3D]] — boardgame 3D: 20 karakter chibi, papan lima ruang, dadu fisika, dan pelajarannya
- [[Proyek-Codenames-3D]]: Codenames 3D dengan tiga tema papan

> [!TIP] Tips Navigasi Obsidian
> Buka **Graph View** (`Ctrl+G`) untuk melihat koneksi antar modul yang sudah diberi warna otomatis berdasarkan tag (`#moc`, `#pipeline`, `#juanda`, `#skyline`, `#livery`, `#troubleshooting`). Catatan baru otomatis tersimpan di folder `notes/`.
