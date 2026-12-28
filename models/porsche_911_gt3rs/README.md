# Porsche 911 GT3 RS (992) — Weissach Edition (`porsche_911_gt3rs`)

Model 3D otomotif Class-A modular untuk **Porsche 911 GT3 RS (992) Weissach Edition** (*Shark Blue*, paket karbon Weissach, velg forged *center-lock* staggered 20"/21" hitam, kaliper rem *Cobalt Blue* 6-piston/4-piston, kokpit LHD dengan *rollcage* karbon & Sport Chrono) dibangun dengan **Blender 5.2 LTS** + AgX PBR pipeline.

## Spesifikasi & Verifikasi
- **Master GLB:** `porsche_911_gt3rs.glb` (`20.40 MB`, glTF 2.0 Y-up, tekstur ter-pack)
- **Dimensi & Grounding:** `P = 4.567 m × L = 2.131 m × T = 1.403 m`, **`Z_min = 0.0000 m`**
- **Kompleksitas:** `739,700` segitiga, `363` mesh, `371` objek, `58` material PBR
- **Rigging Pivot (`AGENTS.md §2`):**
  - `Steering_FL`, `Steering_FR`, `Axle_RL`, `Axle_RR` memegang kaliper rem *Cobalt Blue* (`Brake_Caliper_*`, `Brake_Logo_*`, `Brake_Shield_*`) tetap diam saat roda berputar.
  - `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` memutar velg *center-lock*, baut/ring hub `RS`, ban `PILOT SPORT CUP 2 R` (`275/35 ZR20` depan, `335/30 ZR21` belakang), dan rotor bor-silang 408/380 mm.

## Arsitektur Modular
- `bangun.py` — CLI entry point build, ekspor GLB, preset warna (`shark_blue`, `putih`, `hitam`, `merah`, `hijau`), dan render studio/Zebra.
- `buat_tekstur.py` — generator 9 tekstur PBR/livery prosedural (2×2 carbon twill `1024×1024` albedo/normal/roughness, `gt3rs_side_decal.png`, `porsche_crest.png`, `plate_gt3rs.png`, `gauge_992.png`, `pcm_screen.png`, `leather_n.png`).
- `parts/common.py`, `parts/geometri.py`, `parts/bahan.py`, `parts/studio.py`, `parts/rakit.py` — fondasi permukaan analitik Class-A (`SISI`, `KAPM`, `ATAP`, `DECK_M`, `DEPAN_M`, `BELAKANG_M`), material AgX PBR, dan cyclorama studio.
- `parts/bodi.py`, `parts/kaca.py` — kap mesin Weissach two-tone ber-nostril radiator & *flow vanes*, Porsche Crest, spatbor *frog-eye* terbuka di belakang roda depan + 5-slat louver karbon atas arch + tutup bensin kanan, pintu ber-handle flush & decal `GT3 RS`, intake pinggul samping, atap karbon + 2 sirip atap, kisi mesin belakang ber-strake perak & *ducktail* terintegrasi, kaca fastback + frit + defroster + spion SportDesign twin-stalk.
- `parts/aero.py` — sayap belakang *swan-neck* dual-element Active-DRS tinggi di atas atap + aktuator DRS + endplate karbon, *wake blades* vertikal depan & belakang, *splitter* depan + canards, dan *side skirt* karbon.
- `parts/muka_buntut.py`, `parts/lampu.py` — bumper depan ber-grille honeycomb 3D terbuka + radiator aluminium miring 24°, lampu oval *frog-eye* PDLS+ Matrix LED 4-titik *smoked-black*, *full-width LED light bar* + emblem 3D `P O R S C H E`, apron belakang matte-charcoal, diffuser 6-sirip, plat `GT3 RS`, dan knalpot ganda di tengah.
- `parts/roda.py`, `parts/kolong.py` — velg 7-split-Y *center-lock* 20"/21", ban semi-slick, rotor bor-silang + kaliper biru kobalt, wheel liner, suspensi double-wishbone/multi-link + per kuning, dan undertray venturi.
- `parts/kabin.py` — kokpit LHD lengkap (dasbor 992, klaster 5-dial, Sport Chrono, PCM, konsol PDK, setir Race-Tex ber-4 dial rotari & strip kuning, jok bucket karbon ber-harness merah, dan rollcage karbon).

## Perintah Build & Render
```powershell
# Bangun & ekspor GLB warna default (Shark Blue)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python "C:\Mirza Personal\3d-studio-lab\models\porsche_911_gt3rs\bangun.py" -- --bagian semua --ekspor

# Varian warna lain (putih | hitam | merah | hijau)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python "C:\Mirza Personal\3d-studio-lab\models\porsche_911_gt3rs\bangun.py" -- --bagian semua --warna merah --ekspor --out "C:\Mirza Personal\3d-studio-lab\models\porsche_911_gt3rs\porsche_911_gt3rs_merah.glb"

# Audit kualitas multi-pass (PBR, Zebra, Clay, Wireframe, spec.json)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python "C:\Mirza Personal\3d-studio-lab\tools\inspect_glb.py" -- "C:\Mirza Personal\3d-studio-lab\models\porsche_911_gt3rs\porsche_911_gt3rs.glb" "C:\Mirza Personal\3d-studio-lab\models\porsche_911_gt3rs\inspect" --all-passes
```
