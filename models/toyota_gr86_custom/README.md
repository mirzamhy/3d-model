# Toyota GR86 (ZN8) Custom Widebody — Procedural Class-A 3D Asset

Procedural Blender 5.2 LTS (`bpy` + `bmesh` + `numpy`) Class-A automotive asset for `3d-studio-lab`, synthesizing an ADRO / Rocket Bunny widebody track-spec Toyota GR86 (ZN8) with modular sub-assemblies, calibrated AgX PBR shaders, real physical panel shut lines, and isolated wheel/brake rigging.

## Specs & Verified Geometry (`spec.json`)
- **Wheelbase:** `2.575 m` (`1 unit = 1 meter`, exact vertex grounding `Z_min = 0.0000 m`)
- **Dimensions:** `4.426 m (L) × 2.029 m (W, mirror-to-mirror; 1.948 m widebody flares) × 1.315 m (H)`
- **Complexity:** `334` meshes (`342` scene nodes), `665,008` triangles, `50` calibrated PBR materials
- **Output GLB:** `toyota_gr86_custom.glb` (`~17.8 MB`, glTF 2.0 Y-up, packed textures)
- **Pivot Hierarchy (`AGENTS.md §2`):**
  - Rotating wheels (`Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` — rim, spokes, lug nuts, tire, floating brake rotor) isolated cleanly under stationary knuckles/axles (`Steering_FL/FR`, `Axle_RL/RR` — stationary red 6-piston `Brake_Caliper_*` + dust shields).

## Architecture (`parts/`)
- `parts/common.py` — GR86 metric constants, coordinate contract `B(x, s, z)`, math/mesh utilities, PBR material factory.
- `parts/geometri.py` — Analytical Class-A surface engine (`Medan`, `lembar`, `loft`, `cor`, `baut`, `teks3d`) + locked master surface fields (`SISI`, `KAPM`, `ATAP`, `BAGASI_M`, `DEPAN_M`, `BELAKANG_M`) and landmark contracts.
- `buat_tekstur.py` & `parts/bahan.py` — Pure-NumPy procedural PBR textures (`2×2` twill carbon albedo/normal/roughness, heat-blued burnt-titanium gradient, digital track gauge cluster, telemetry infotainment, leather grain) + 4 body paint presets (`gunmetal`, `merah`, `hitam`, `putih`).
- `parts/bodi.py` & `parts/kaca.py` — Class-A body panels cut with physical 1.8 mm shut lines, rolled bevels & dark inner flanges (double-bubble roof, vented carbon hood & fenders, frameless doors, fuel filler door, trunk garnish & 3D Toyota/GR86 emblems) + curved glazing, defroster lines, wipers & carbon aero mirrors.
- `parts/aero.py` — Riveted ADRO/Rocket Bunny widebody overfenders with hollow front extractor vents, sculpted side skirts + carbon shark-fin winglets, carbon front splitter + canards + stainless tie-rods, integrated carbon ducktail, and tall CNC swan-neck carbon GT wing.
- `parts/muka_buntut.py` & `parts/lampu.py` — Custom front/rear bumpers, open 3D hexagonal honeycomb grille over a visible 21-row bar-and-plate aluminum FMIC + charge pipes + red tow strap, 4-strake carbon rear diffuser + triangular F1 rain light, quad burnt-blue titanium exhaust tips, 3D-embossed `GR 86` plate, and multi-layer GR86 J-DRL headlights & C-blade taillights.
- `parts/roda.py` & `parts/kolong.py` — Staggered 18" forged split-5 Y-spoke deep-concave wheels, 255/35 & 275/35 R18 semi-slick `PROXES R888R` tires with negative track camber (`-2.4°` F / `-3.2°` R), 355 mm slotted/drilled floating rotors + red 6-piston `GR` calipers, sealed widebody arch liners, flat undertray, coilover suspension & exhaust midpipe.
- `parts/kabin.py` — Full RHD track-street cockpit: horizontal GR86 dashboard, illuminated digital cluster & telemetry screen, flat-bottom Alcantara steering wheel with red 12-o'clock stripe, short-throw shifter, drilled aluminum pedals, carbon-shell Alcantara bucket seats, and red 4-point track half-cage visible through the rear glass.

## Build & Render Commands (PowerShell 5.1)
```powershell
# Rebuild master GLB (default: gunmetal; optional: --warna merah|hitam|putih)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python bangun.py -- --bagian semua --ekspor

# Render Track Red variant to a separate GLB + hero shot
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python bangun.py -- --bagian semua --warna merah --ekspor --out toyota_gr86_custom_red.glb --pandang hero_kiri --sampel 40 --awalan red_

# Multi-pass GLB QA (PBR, Zebra, Clay, Wireframe + spec.json)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python ..\..\tools\inspect_glb.py -- toyota_gr86_custom.glb inspect --all-passes

# Launch in clay2final Web Studio or scaffold a showcase video project
node ..\..\cli\clay2final.mjs studio
node ..\..\cli\clay2final.mjs init gr86-reel --model toyota_gr86_custom
```
