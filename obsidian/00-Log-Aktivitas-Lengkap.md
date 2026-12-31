---
title: Log Aktivitas Lengkap (Fase 0 – Final v3)
tags:
  - log
  - changelog
  - 3d-studio
  - juanda
created: 2026-12-22
---

# 00 — Log Aktivitas Lengkap

Dokumen ini mencatat secara kronologis **semua hal yang telah dikerjakan** dari riset awal hingga video final Bandara Internasional Juanda v3 selesai diverifikasi.

Kembali ke [[Home]] · Lihat visual alur di [[Pipeline-3D-Video.canvas]].

---

## Ringkasan Timeline Pengerjaan

| Fase | Fokus Utama | Output Kunci | Detail |
| :---: | :--- | :--- | :--- |
| **Fase 0** | Riset Paper, Repo & Inspeksi GLB | `docs/RESEARCH.md`, `tools/inspect_glb.py` | [[02-Riset-Paper-Repo-dan-Data-GIS]] |
| **Fase 1** | Pemodelan & Video Skyline R34 + WALL-E | `skyline_r34.glb`, `walle.glb`, `skyline_r34_reel.mp4` | [[03-Proyek-Skyline-R34-dan-WALLE]] |
| **Fase 2** | Riset Lengkap Bandara Juanda & AirNav ATC | 63 tile satelit + `z=19`, 1.311 elemen OSM, 28 foto | [[02-Riset-Paper-Repo-dan-Data-GIS]] |
| **Fase 3** | Swarm 4 Sub-Agent Aset 3D Juanda | 10 file `.glb` + `airport_life.glb` | [[04-Proyek-Bandara-Juanda-3D-Assets]] |
| **Fase 4** | Video Juanda v1 (24 detik) | `juanda_takeoff_reel.mp4` v1 (720 frame) | [[06-Scene-ThreeJS-Audio-dan-Evolusi-v1-v3]] |
| **Fase 5** | Upgrade Kepadatan & Draft HTML v2 (32 detik) | `preview_frames_v2/`, `draft_storyboard.html` | [[06-Scene-ThreeJS-Audio-dan-Evolusi-v1-v3]] |
| **Fase 6** | Upgrade v3: 4K Livery Resmi + Golden Morning | `b737_garuda.glb` 4K, `draft_storyboard_v3.html` | [[05-Garuda-B737-4K-Livery-dan-Geometri]] |
| **Fase 7** | Fix Mesin CFM56 Bulat + Audio 32s + Render Final | `juanda_takeoff_reel.mp4` v3 (960 frame, `23,62 MB`) | [[05-Garuda-B737-4K-Livery-dan-Geometri]] |

---

## Rincian Aktivitas per Fase

### Fase 0 — Riset Teknologi & Pipeline 3D-to-Video
- Mengkaji 8 paper ilmiah 2023–2026 tentang *procedural 3D modeling* berbasis kode & *visual self-refinement*.
- Mendata repo open-source (`infinigen`, `blender-mcp`, `Procedura`, `Remotion`, `Vawe`, dll.) dan sumber `.glb` bebas lisensi.
- Membangun [inspect_glb.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/inspect_glb.py) untuk inspeksi otomatis dimensi, *triangle count*, material, dan render multi-sudut lewat Blender 5.2 headless.
- Mempelajari `ferrari.glb` (`358.788` tris) dan `RobotExpressive.glb` (`3.314` tris) sebagai referensi struktur hirarki.

### Fase 1 — Nissan Skyline GT-R R34 & WALL-E
- Membuat skrip prosedural [build_r34.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/skyline_r34/build_r34.py) menghasilkan `skyline_r34.glb` (`4,29 MB`) dan `skyline_r34_clay.glb` (`3,48 MB`).
- Membuat skrip prosedural [build_walle.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/build_walle.py) menghasilkan `walle.glb` (`8,75 MB`).
- Membangun scene Three.js 9:16 dua pass (Clay pastel → Beat drop `7.60s` → Hutan hujan basah reflektif), audio 126 BPM `20.000s`, dan merender [skyline_r34_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/video-skyline/skyline_r34_reel.mp4) (`600` frame, `17,84 MB`, `7,48 Mbps`).
- Melakukan 3 kali polesan preview (framing, bloom threshold `0.90 → 2.25 → 3.0`, refleksi aspal 9-tap blur, motion blur 3 *sub-sample* fokus velg).

### Fase 2 — Riset Mendalam Bandara Internasional Juanda (`WARR / SUB`)
- Menarik data vektor **OpenStreetMap Overpass API**: `245` elemen awal → diperluas menjadi **`1.311` elemen** (`1.000` poligon bangunan + `22` taxiway bernomor `N1–N10`, `NP1–NP2`, `S1–S6`, `SP1–SP2`).
- Mengunduh & menjahit **63 tile satelit Esri World Imagery** (`z=15` overview & 4× zoom `z=17` ~1,2 m/px), ditambah zoom sub-meter **`z=19` (~0,30 m/px)** tepat di atas Menara ATC 63 m dan `Gedung Radar`.
- Mengumpulkan **28 foto referensi Wikimedia Commons** (`12` v1 + `16` v2) beserta atribusi `credits.json`.
- Mengoreksi temuan penting: `Gedung Radar` bukan kubah radome bola putih, melainkan **gedung operasi abu-abu datar + menara kisi baja merah-putih**.
- Mendokumentasikan standar marka/lampu **ICAO Annex 14** Runway 10/28 (`3.000 × 45 m`) dan frekuensi radio asli `WARR` (`ATIS 128.2`, `Ground 118.9/119.15`, `Tower 118.3/118.1`, `Approach 125.1`).
- Mengunduh & menginspeksi `B737_nologo.glb` dan `A320_nologo.glb` (menemukan keduanya *single merged mesh*, sehingga pesawat hero wajib dibangun prosedural).

### Fase 3 — Swarm Paralel 4 Sub-Agent (Aset 3D Juanda)
1. **Terminals & Landmarks Engineer:** `terminal1_juanda.glb`, `terminal2_juanda.glb`, `juanda_landmarks.glb`, `gse_props.glb`.
2. **AirNav ATC Tower & Radar Engineer:** `atc_tower_juanda.glb` (`63 m` / spire `70,58 m`), `gedung_radar.glb`, `south_smr_tower.glb`.
3. **Garuda B737-800 Hero Aircraft Engineer:** `b737_garuda.glb` skala asli dengan origin pas di roda utama MLG, bilah CFM56 berputar, & roda *retract*.
4. **Audio & Video Pipeline Engineer:** `make_juanda_audio.py`, `scene.html` (intro `Claude + Blender` dicoret → `Gemini Neon + Three.js`), dan `render_video.mjs`.

### Fase 4 — Video Bandara Juanda v1 (24 detik)
- Merakit 10 GLB ke Three.js dalam format 9:16 pagi cerah sedikit berawan Surabaya.
- Memperbaiki framing 39,5 m B737-800, *swoop* kamera `6.2s`, awan cumulus, & finale `16.8–22.0s`.
- Merender MP4 v1 (`720` frame, `24.000s`, `9,85 MB`) dan verifikasi `ffprobe`.

### Fase 5 — Feedback Kepadatan & HTML Draft Storyboard v2 (32 detik)
- Menanggapi feedback user (*"masih sepi, kurang orang, transisi terlalu singkat, minta HTML draft PNG dulu sebelum render"*):
  - Membangun `airport_life.glb` (`1,02 MB`: marshaller berlengan gerak, teknisi, penumpang ber-koper, bus apron, follow-me car, traktor bagasi + gerobak, *belt loader*, catering hi-lift, GPU cart, taksi biru/MPV/SUV, gantry jalan, rambu `N5 | 28-10`, rumah kampung).
  - Memperpanjang video jadi **`32.000s`**, menambahkan *scan-line wipe* cyan (`7.50–8.85s`) tepat di Terminal 1, dan memberi waktu ~9,5 detik untuk detail bangunan, boulevard, apron, dan ATC.
  - Merender `16` PNG ke `preview_frames_v2/`, memperbaiki *edge* awan, lengkungan palem, plaza beton AirNav, posisi marshaller, dan sawah tergenang.
  - Membuat `draft_storyboard.html` (lightbox interaktif) dan `draft_storyboard_inline.html` (dengan fix kontras CSS `.p-bldg` di mode terang).

### Fase 6 — Upgrade v3: 4K Livery Resmi & Golden Morning `06:30 WIB`
- Menjalankan 2 sub-agent paralel:
  - **Track A (`b737_garuda.glb` 4K):** Unduh SVG resmi Wikimedia (`Garuda_Indonesia_Logo.svg`, `SkyTeam_logo.svg`, `Lion_Air.svg`, `Citilink_Logo.svg`), rasterisasi transparan via Chrome headless, ganti ekor menjadi **5 helai *Nature's Wing* penuh 4K** tanpa burung putih kecil di puncak, tambah normal map panel/rivet 4K, stensil `DANGER / JET INTAKE` un-mirrored, perbaiki hidung lancip B737-800, & buat paket tekstur 2K **Lion Air (`PK-LKP`)** + **Citilink (`PK-GQL`)**.
  - **Track B (`scene.html`, `scene.js`, `render_video.mjs`):** `anisotropy 16x` pada semua GLB, pencahayaan Golden Morning `06:30 WIB`, *wireframe* arsitektur pada fase clay, lalu lintas taksi/MPV/bus & kanstin di boulevard, plaza AirNav (bendera berkibar, bundaran bunga, *Pos Satpam*, mobil dinas), kabel GPU & tug di apron, kloning B737 Lion/Citilink (`flipY = false`), sawah organik reflektif + palem di pematang + 2 klaster kampung + gunung, *heat shimmer* CFM56, landing light flare, jet-blast *micro-shake*, subtitle radio `TWR 118.3`, serta fix framing *Vr Rotate*.
- Inspeksi visual 16 frame v3 lalu melakukan 1 putaran *micro-polish* (sawah tergenang tidak silau putih, kontras HUD di `31.0s`, kamera `GEAR UP` `28.9s`, staf AirNav berseragam putih tanpa koper, bunga bundaran organik).
- Menyusun & menampilkan `draft_storyboard_v3_inline.html` + `draft_storyboard_v3.html`.

### Fase 7 — Perbaikan Mesin Bulat, Audio 32s & Render Final MP4
- Mengubah `cfm_cross_section` & `prof` pada [build_b737_garuda.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/models/build_b737_garuda.py) dari *flat-bottom* menjadi **lingkaran murni** (`r_z_bot == r_z_top == r_x`, radius maks `1,030 m`).
- Meng-upgrade [make_juanda_audio.py](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/make_juanda_audio.py) dari `24.000s` menjadi **`32.000s` exact** (`1.536.000` sample @ `48 kHz` stereo, peak `-1.00 dBFS`, `0` clipping).
- Rebuild `b737_garuda.glb` lewat Blender 5.2 dan inspeksi visual `engine_gear_closeup.png`, `front.png`, `side.png`.
- Menjalankan render penuh **960 frame** (`node render_video.mjs`): selesai dalam **`1284.2s` (~21m 24s, rata-rata `1,33s/frame`)** menghasilkan [juanda_takeoff_reel.mp4](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/video/juanda_takeoff_reel.mp4) (`23,62 MB`).
- Verifikasi akhir `ffprobe` + ekstraksi 6 frame MP4 (`8.1s`, `10.8s`, `15.6s`, `21.8s`, `26.4s`, `31.0s`) ke `mp4_verify_strip_v3.png` — seluruhnya bersih tanpa error.

### Fase 8 — Perbaikan Fondasi (2026-12-22)
- **Git:** repo lokal dibuat. Commit pertama menyimpan kondisi sebelum perbaikan.
- **Three.js r178** disalin ke `vendor/three/`, jadi render tidak bergantung lagi pada folder `remotion-video`.
- **Path relatif** di semua skrip. Diuji dengan build dan preview dari salinan proyek di folder lain.
- **WALL-E ber-rig:** 518 bagian di bawah 26 sendi, bentuk diam sama dengan versi lama. Kontrolnya di `walle_rig.js`.
- **Skyline dirender ulang:** arah percikan air tidak lagi tertinggal satu frame dari kamera.
- **Warna kedua MP4** diubah dari *full range* BT.601 ke *limited range* BT.709. Juanda dikonversi dari MP4 lama (CRF 13), bukan dirender ulang.

### Revisi v4 Juanda (MP4 sudah dirender)
- **Warna & udara:** aspal abu-abu, rumput kusam, langit awan shader, kabut, atap cokelat, siluet kota (`buildSurabayaBackdrop`).
- **Kendaraan:** `models/build_vehicles.py` membuat `vehicles.glb` (21 model). Nama objek yang sama menggantikan model kotak lama di `airport_life.glb` dan `gse_props.glb`.
- **Penempatan:** belt loader dan katering menghadap pintu kanan pesawat, parkiran memakai `InstancedMesh`.
- **Atap Terminal 1:** proporsi diukur dari `02_Airport_ext.jpg` (tinggi ~27% lebar, puncak ~13%), ditambah 4 atap samping. Bangun ulang T1 saja: `blender -b --factory-startup --python build_juanda_terminals.py -- --only-t1`.
- **Detail tekstur:** `addSurfaceDetail` di `scene.js` menambah butiran, noda, retak, cat aus, bekas air hujan, dan genteng berbaris (jenis: concrete, asphalt, wall, roof, paint). Tiap lapisan memudar sebelum lebih kecil dari satu piksel supaya tidak berkedip. Kanvas apron digambar 3x lebih tajam.
- **Render paralel:** `node render_video.mjs --frames=0-437` dan `--frames=438-959` ke `parts/`, lalu gabung dengan ffmpeg concat + `audio.wav`. Dua proses saja; RAM laptop hampir penuh.
- **Label bawah dihapus** (lokasi, telemetri, radio ATC) atas permintaan user: video lebih bersih tanpa penjelasan di bawah.
- **Preview sebagian:** `node render_video.mjs --preview=9.5,10.8`. Argumen salah ketik kini ditolak, dan MP4 lama baru diganti setelah render selesai.

## Model F1 Red Bull RB20 (22 Desember 2026)

- `models/rb20/`: model, livery, `rb20.glb` (8,33 MB), dan `viewer.html`. Detail di [[12-Proyek-F1-Red-Bull-RB20]].
- Reel belum dibuat.

## Bedah Swarm 5 Video Referensi & Upgrade Pipeline v2 (24 Desember 2026)

- **Swarm 4 sub-agent** membedah 5 video referensi (GT3 RS Opus 5.5 vs 5.6, Desert Nomad prompt diff 5-pass, Koenigsegg One:1 1v1, Jakarta 3D City OSM/Three.js, dan Rome/Florence Walkable 3D City).
- **Obsidian baru:** [[17-Bedah-5-Video-Referensi-3D-AI]] + [[18-Playbook-Prompt-dan-Pipeline-v2]] + 5 *contact sheet* berlabel di `obsidian/attachments/bedah-video/`.
- **Agent docs & skill baru:** [AGENTS.md](file:///C:/Mirza%20Personal/3d-studio-lab/AGENTS.md) dan [.claude/skills/3d-studio-pipeline/SKILL.md](file:///C:/Mirza%20Personal/3d-studio-lab/.claude/skills/3d-studio-pipeline/SKILL.md).
- **Upgrade tooling QA:** [inspect_glb.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/inspect_glb.py) diperluas dengan flag opsional `--zebra`, `--clay`, `--wireframe`, dan `--all-passes` (mode default tetap kompatibel).
- **Update doc lama:** `09-SOP`, `16-Papan-Referensi`, `templates/Template-Referensi.md`, `Home.md`, dan `docs/RESEARCH.md` (Section 5).

## Pipeline CGI, Animasi & VFX Green-Screen (Blender 5.2 + Three.js r178, 24 Desember 2026)

- **Obsidian baru:** [[19-Alur-Produksi-CGI-VFX-Blender-ThreeJS]] + 2 *proof sheet* render asli di `obsidian/attachments/cgi-vfx/`.
- **3 tool VFX/CGI reusable baru:**
  - [cgi_multipass_render.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/cgi_multipass_render.py) (Cycles `HIP` AMD Radeon 780M shadow catcher + pass `beauty_rgba`, `ao`, `mist_depth`, `comp_over_bg`).
  - [vfx_compositor.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/vfx_compositor.py) (headless Blender 5.2 `CompositorNodeKeying` + `ColorSpill` + Light-Wrap + `AlphaOver` + `Bloom`).
  - [three_greenscreen_stage/](file:///C:/Mirza%20Personal/3d-studio-lab/tools/three_greenscreen_stage/index.html) (stage Three.js r178 real-time dengan shader YCbCr sRGB green-screen + despill + light-wrap + `ShadowMaterial`).
- **Update doc & skill:** `AGENTS.md`, `.claude/skills/3d-studio-pipeline/SKILL.md` (Track E), `Home.md`, dan `09-SOP`.

## Breakdown Clay, MatCap & Pastel/Mint-Green Part-ID CGI (24 Desember 2026)

- **Obsidian baru:** [[21-Breakdown-Clay-MatCap-dan-Pass-CGI]] + 2 *proof sheet* di `obsidian/attachments/cgi-breakdown/`.
- **2 tool breakdown baru:**
  - [blender_cgi_breakdown.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/blender_cgi_breakdown.py) (Blender 5.2 headless: `Wireframe`, `Zebra`, `Grey Clay + AO`, `Pastel/Mint Part-ID Clay`, `Exploded`, `Final PBR`, dan `06_breakdown_wipe.png` diagonal 5-band).
  - [cgi_breakdown_stage/](file:///C:/Mirza%20Personal/3d-studio-lab/tools/cgi_breakdown_stage/index.html) (Three.js r178 real-time studio: `5-Band`, `2-Layer Wipe`, `Single Pass`, 7 shader pass termasuk `Mint-Green` & `MatCap Sculpt`, plus slider `Explode Parts` dan `Auto-Animate Reel`).

## Rilis Open-Source `clay2final` v1.0.0 — Ready to Deploy (24 Desember 2026)

- **Lisensi & Repo Hygiene:** [LICENSE](file:///C:/Mirza%20Personal/3d-studio-lab/LICENSE) (MIT — Mirza Muhyidin), [THIRD_PARTY_NOTICES.md](file:///C:/Mirza%20Personal/3d-studio-lab/THIRD_PARTY_NOTICES.md), [README.md](file:///C:/Mirza%20Personal/3d-studio-lab/README.md), [CONTRIBUTING.md](file:///C:/Mirza%20Personal/3d-studio-lab/CONTRIBUTING.md), [package.json](file:///C:/Mirza%20Personal/3d-studio-lab/package.json), [vercel.json](file:///C:/Mirza%20Personal/3d-studio-lab/vercel.json), `.gitignore` (menjaga aset eksperimen lokal berat tetap aman di disk dan tidak ikut push).
- **CLI Zero-Dependency:** [cli/clay2final.mjs](file:///C:/Mirza%20Personal/3d-studio-lab/cli/clay2final.mjs) (`doctor`, `init`, `studio`, `inspect`, `breakdown`, `render --mode previs|clay|final`, `verify`).
- **Deployable Web Studio:** [studio/](file:///C:/Mirza%20Personal/3d-studio-lab/studio/index.html) + [examples/showcase-reel/](file:///C:/Mirza%20Personal/3d-studio-lab/examples/showcase-reel/project.json) + [schemas/project.schema.json](file:///C:/Mirza%20Personal/3d-studio-lab/schemas/project.schema.json) + GitHub Actions (`ci.yml` & `deploy-pages.yml`).

## Standar Pemfolderan Proyek, Retensi Penyimpanan & Katalog Obsidian (24 Desember 2026)

- **Struktur Proyek Baru (`clay2final init`):** Scaffolding standar `projects/<slug>/` berisi `reference/`, `model/`, `video/audio/`, `frame/` (aman dihapus), `project.json`, dan `README.md`, lengkap dengan opsi `--model <id-or-glb>` untuk memakai ulang model 3D dari katalog. Default output `clay2final render` otomatis masuk ke `video/<mode>.mp4` atau `frame/preview_<mode>/`, dengan flag opsional `--clean-frames` setelah render `final`.
- **Manajemen Penyimpanan (`clay2final clean`):** Audit disk *dry-run* default dengan kebijakan retensi 3-Tier (Tier 1 wajib simpan, Tier 2 cache/frame/parts aman dihapus, Tier 3 draft MP4 & WAV opsional lewat `--include-drafts`).
- **Jembatan Obsidian (`cli/obsidian_bridge.mjs` & `clay2final catalog`):** Indeks otomatis semua file `.glb` (ukuran, jumlah mesh/tris/material, bounding box, skrip builder, pratinjau visual, dan wikilink referensi) ke [[22-Katalog-Model-3D-dan-Manajemen-Proyek]] serta pembuatan catatan proyek otomatis di `obsidian/notes/Proyek-<slug>.md` saat menjalankan `clay2final init` di dalam repo.

---

## Aset Kota dan Empat Miniatur (24 Desember 2026)
- 101 objek kota dalam tiga tingkat bentuk (303 GLB) di `models/kota/glb_v2`. Uji gerak 586 dari 586 lulus.
- Empat miniatur (kota, perkotaan, pelabuhan, pedesaan) di `projects/kota-miniatur`, bisa dijelajahi di peramban, plus video 48 detik.
- Katalog di catatan 22 kini meringkas pustaka kota satu baris per folder.
- Catatan: [[23-Aset-Kota-dan-Miniatur]], [[Proyek-kota-miniatur]], [[Ref-Kota]].

## Kendaraan Detail, Manekin Rambut/Kerudung & UNAIR Kampus C (25 Desember 2026)

### Kendaraan Detail (Vario 160 v1–v3, Scoopy, BeAT, NMAX Turbo WIP)
- Vario 160 ABS putih doff: iterasi v1 Gate 0–3 (*layered quad-cage* + *camera solve* 3 foto di `models/honda_vario_160/`), v2 (`models/honda_vario_160_v2/`), hingga v3 selesai (dek dalam, speedometer, saklar, grip, kabel gas, dan sayap setang).
- Honda Scoopy Stylish Brown selesai: diukur dari foto resmi AHM, lolos uji melayang, tabrakan, dan simetri.
- Honda BeAT Deluxe biru doff selesai: lebar sama dengan data resmi, lolos uji yang sama.
- Yamaha NMAX Turbo (*WIP*): kalibrasi 36 sudut, garis fitur 3D, titik muka, dan kulit awal sudah dimulai (`models/yamaha_nmax_turbo/CATATAN-LANJUT.md`).
- 26 Desember 2026: Yamaha NMAX Turbo selesai (biru-abu doff, pelek perunggu). Ukuran selisih paling besar 4 mm dari data resmi, lolos uji melayang, tabrakan, dan putaran setang. `CATATAN-LANJUT.md` diganti `README.md` di folder yang sama.
- 26 Desember 2026: Toyota Avanza 1.5 G CVT selesai (`models/toyota_avanza/`), mobil pertama. Bodi, kabin tiga baris, dan poros untuk pintu, bagasi, setir, dan roda. Panjang lebih 16 mm dari data resmi, ukuran lain selisih paling besar 3 mm.
- 26 Desember 2026: Mitsubishi Pajero Sport Dakar Ultimate selesai (`models/mitsubishi_pajero_sport/`), mobil kedua. Kabin hitam-marun tiga baris, layar tegak, dan poros untuk pintu, bagasi, setir, dan roda. Panjang lebih 23 mm dari data resmi, ukuran lain selisih paling besar 3 mm.
- 27 Desember 2026: Honda Brio RS CVT selesai (`models/honda_brio/`), mobil ketiga. Kabin hitam berjahit jingga, speedometer berbingkai merah, dan poros untuk pintu, bagasi, setir, dan roda. Panjang sama dengan data resmi, lebar bodi lebih 3 mm.
- 27 Desember 2026: Honda HR-V RS e:HEV selesai (`models/honda_hrv/`), mobil keempat. Kabin hitam berlis merah, atap kaca, dan poros untuk pintu, bagasi, setir, dan roda. Panjang lebih 8 mm dan tinggi kurang 8 mm dari data resmi, lebar bodi kurang 1 mm.
- Catatan: [[24-Alur-Kerja-Kendaraan-Detail]].

### Manekin Rambut & Kerudung
- Penambahan 16 gaya rambut (versi detail dan sederhana) serta 5 gaya kerudung beserta skrip generator prosedural di `models/manekin/rambut/` dan `models/manekin/kerudung/`.
- Pembaruan pilihan gaya & warna rambut/kerudung di `models/manekin/viewer.html` serta laporan uji gerak otomatis (`hasil_uji_rambut.json`, `hasil_uji_kerudung.json`).

### UNAIR Kampus C (MERR-C)
- Masterplan 61,3 Ha dari data OSM (`unair_kampus_c_full.glb`, `7,36 MB`) plus 6 blok ringan di `unair-kampus-c/models/buildings/`.
- 5 gedung hero berdetail tinggi: Rektorat UNAIR (`11,75 MB`), Masjid Ulul 'Azmi (`8,57 MB`), GKB NANO / FTMM (`32,47 MB`), Gedung NANI / Farmasi (`32,84 MB`), dan ACC UNAIR (`22,81 MB`).
- Dokumentasi *post-mortem* dan QA checklist 4-gate di `unair-kampus-c/QA_CHECKLIST_GEDUNG.md`.
- Catatan: [[25-Proyek-UNAIR-Kampus-C]], [[Ref-UNAIR-Kampus-C]].
- **Revisi 26 Desember 2026:** lima gedung detail dibetulkan lalu dipasang ke *masterplan* (`49,42 MB`, 819.826 segitiga), empat gedung yang hilang ditambahkan, dan sumber foto dicantumkan di `THIRD_PARTY_NOTICES.md`. Ukuran di atas adalah ukuran sebelum revisi.

## Hewan: Kuda Perang dan Beruang Grizzly (27 Desember 2026)

- **Kuda perang** berzirah (`models/kuda_perang/`, 29 MB) dan **beruang grizzly v2** (`models/beruang_v2/`, 68 MB). Beruang v1 diganti karena terbaca seperti landak.
- **Beruang ringan:** `beruang_v2_ringan.glb`, 93.234 segitiga, 9,2 MB. Bobot perut dan langkahnya dibetulkan memakai data gerak grizzly sungguhan. Versi penuh tidak ditimpa dan masih memakai gerakan lama.
- **Obsidian baru:** [[26-Cara-Membuat-Hewan-Kuda-dan-Beruang]].

## Mobil Balap untuk Game (28 Desember 2026)

- **BMW M4 GT3 EVO** (`models/bmw_m4_gt3/`) untuk game balapan: versi detail 342.831 segitiga dan versi balap 97.881 segitiga. Lihat [[24-Alur-Kerja-Kendaraan-Detail]].
- **Mercedes-AMG GT3 Evo** (`models/mercedes_amg_gt3/`): versi detail 365.698 segitiga dan versi balap 115.402 segitiga. Lihat [[24-Alur-Kerja-Kendaraan-Detail]].
- **Ferrari 296 GT3** (`models/ferrari_296_gt3/`): versi detail 337.927 segitiga dan versi balap 100.204 segitiga. Lihat [[24-Alur-Kerja-Kendaraan-Detail]].
- **Lamborghini Huracán GT3 EVO2** (`models/lamborghini_huracan_gt3/`): versi detail 338.294 segitiga dan versi balap 104.295 segitiga. Lihat [[24-Alur-Kerja-Kendaraan-Detail]].
- **Panduan untuk Gemini:** [[27-Panduan-Kendaraan-untuk-Gemini]], ditambah `tools/mulai_kendaraan.py` (menyiapkan folder dan alat ukur) dan `tools/cek_garis.py` (menandai garis ukur yang janggal).

## Inventaris File & Ukuran Eksak

| Kategori | File | Ukuran |
| :--- | :--- | :---: |
| **Skyline R34** | `models/skyline_r34/skyline_r34.glb` | `4.290.244` B (`4,09 MB`) |
| **Skyline Clay** | `models/skyline_r34/skyline_r34_clay.glb` | `3.482.496` B (`3,32 MB`) |
| **WALL-E** | `models/walle/walle.glb` | `8.749.768` B (`8,34 MB`) |
| **Video Skyline** | `video-skyline/skyline_r34_reel.mp4` | `17.774.838` B (`16,95 MB`) |
| **Hero Garuda B737-800** | `juanda-airport/models/b737_garuda.glb` | `6.954.024` B (`6,63 MB`) |
| **Terminal 1** | `juanda-airport/models/terminal1_juanda.glb` | `6.452.640` B (`6,15 MB`) |
| **Terminal 2** | `juanda-airport/models/terminal2_juanda.glb` | `5.787.252` B (`5,52 MB`) |
| **ATC Tower 63 m** | `juanda-airport/models/atc_tower_juanda.glb` | `4.265.652` B (`4,07 MB`) |
| **Gedung Radar** | `juanda-airport/models/gedung_radar.glb` | `2.328.480` B (`2,22 MB`) |
| **South SMR Tower** | `juanda-airport/models/south_smr_tower.glb` | `675.952` B (`660 KB`) |
| **Landmarks** | `juanda-airport/models/juanda_landmarks.glb` | `9.832.896` B (`9,38 MB`) |
| **GSE Props** | `juanda-airport/models/gse_props.glb` | `372.504` B (`364 KB`) |
| **Airport Life** | `juanda-airport/models/airport_life.glb` | `1.016.048` B (`992 KB`) |
| **Audio Juanda 32s** | `juanda-airport/video/audio.wav` | `6.144.044` B (`5,86 MB`) |
| **Video Juanda Final v3** | `juanda-airport/video/juanda_takeoff_reel.mp4` | `32.512.957` B (`31,01 MB`) |
| **Kode Scene Juanda** | `juanda-airport/video/scene.js` | `129.127` B |
| **Kode Builder B737** | `juanda-airport/models/build_b737_garuda.py` | `120.998` B |
