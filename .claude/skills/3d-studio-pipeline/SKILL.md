---
name: 3d-studio-pipeline
description: Procedural 3D modeling, prompt engineering, multi-pass visual QA, and OSM/Three.js city & video production workflows for 3d-studio-lab using Blender 5.2, Three.js r178, and FFmpeg.
---

# 3D Studio Lab Pipeline Skill

Use this skill when building, upgrading, auditing, or rendering 3D assets, cinematic scenes, real-world cities, or deterministic Three.js videos in `C:\Mirza Personal\3d-studio-lab`.

Read `AGENTS.md` for global repo rules and `obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md` for detailed Indonesian templates and shader recipes.

## Track Selector

Choose the track matching the user's request:

| Track | Use When | Primary Reference |
| :--- | :--- | :--- |
| **A. Class-A Hard-Surface / Vehicle** | Building or upgrading hero cars, aircraft, mechs, or product shells in Blender `bpy` | `obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md` (Playbook A & C) |
| **B. 4-Layer Cinematic Scene** | Prompting or scripting Blender narrative environments, terrain, cloth, atmospherics | `obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md` (Playbook B) |
| **C. Real-World 3D City (Dual-Mode)** | Turning OSM + NASA DEM + ESRI satellite data into a walkable Three.js explorer or cinematic film | `obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md` (Playbook D) |
| **D. Deterministic Three.js Reel** | Turning `.glb` assets + procedural audio into a verified H.264/AAC MP4 | `obsidian/09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol.md` |
| **E. CGI / VFX / Green-Screen ("Ijo-Ijo")** | Cycles shadow catcher, AOV passes, green-screen keying/despill/light-wrap, or live virtual production stage | `obsidian/19-Alur-Produksi-CGI-VFX-Blender-ThreeJS.md` |

---

## Track A — Class-A Hard-Surface / Vehicle (8-Stage Workflow)

Never build curved hero vehicle shells via a single 45k-vertex loft + destructive Boolean cuts. Execute these 8 stages in order:

1. **Measure:** Calibrate multi-view reference photos (PnP camera match like `models/rb20/build_rb20.py` or orthographic blueprint overlay) and record a metric landmark table `(x, y, z)` in meters.
2. **Feature Curves:** Fit smooth 3D Bézier/spline curves through landmarks (roofline, beltline, hood crown, fender ridge, rocker sill, arch profiles).
3. **Control Cage:** Stitch feature curves into a **sparse all-quad SubD control cage** with concentric arch loops and continuous longitudinal flow.
4. **Subdivide + Zebra Gate:** Apply `SUBSURF` (level 2–3) and inspect **Zebra-stripe reflection continuity** across the uncut master skin before cutting any panel.
5. **Cut Panels:** Split along real shut lines while preserving continuous normals across gaps (Shrinkwrap / Data Transfer from master guide + `Solidify` flange + `Bevel` `0.5–1.5 mm`, gap `1.5–3 mm`).
6. **Hollow Cut-Through Vents & Internals:** Cut real louver blades, NACA ducts, and large-cell hex grilles with dark/metallic backing cavities (radiators, manifolds, heat shields, chassis floor, interior cabin).
7. **Assemble Modular Sub-Assemblies:** Separate collections/pivots for chassis, cabin, wheels (`Wheel_FL/FR/RL/RR` vs stationary `Brake_Calipers`), drilled ceramic rotors, lamps (bucket + LEDs + reflector + clear lens), aero/actuators, and badges.
8. **Calibrated PBR & Softbox Cyclorama:**
   - Clearcoated automotive paint (`Metallic 0.0–0.85`, `Roughness 0.15–0.35`, `Coat Weight 1.0`, `Coat Roughness 0.02–0.05`).
   - Clearcoated 2×2 twill carbon (`UV-aligned weave normal + roughness`, `Coat Weight 1.0`, `Coat Roughness 0.03–0.08`, `IOR 1.5`).
   - Polycarbonate lamp lenses (`Transmission`/`Alpha`, `IOR 1.49–1.52`, clearcoat reflections over modeled internal optics).
   - Iterate **close-up QA per sub-assembly** (headlight → wheel/brake → louver/intake → rear grille/exhaust → cabin → full turntable).

---

## Track B — 4-Layer Cinematic Environment & 5-Pass QA

Before writing scene code, write a structured brief specifying all 4 depth layers:
- **Subject & Hero Gear:** Multi-part silhouette, gear/straps, believable pose/weight shift, weathered PBR.
- **FG Layer:** Micro-displaced terrain ripples/cracks, framing rocks/debris, stakes/cables/pennants.
- **MG Layer:** Narrative anchor / kitbash massing bridging FG to BG (wreckage, vehicles, viaducts).
- **BG Layer:** Monumental silhouette spaced for aerial perspective (citadel, skyline, mesas, mountains).
- **Light, Atmosphere & Secondary Motion:** Low-angle backlit/rim key light (`contre-jour`), heterogeneous volumetric haze/dust sheets, simulated quad cloth with tattered hems sharing a wind field, `AgX` grading + glare.
- **Negative Constraints:** No smooth featureless Perlin dunes, no flat primitive mannequins, no sterile uniform shadows, no plastic saturation, no fog hiding bad geometry.

Run diagnostic passes independently: **Wireframe → Clay/AO+Cavity → Direct PBR (no fog) → Volumetric Beauty** (+ **Zebra** on hard-surface assets).

---

## Track C — Real-World 3D City (OSM + NASA DEM + ESRI + Three.js)

Parameterize every city generator by `(lat0, lon0)` so switching cities only changes two coordinates:
1. **Ground:** NASA DEM elevation mesh + equirectangular local-meter projection (`x = (lon-lon0)*111320*cos(lat0)`, `z = -(lat-lat0)*110540`) + OSM rivers, roads, parks, and building polygons.
2. **Massing Extrusion:** Extrude all footprints (walls + Earcut roofs).
3. **Height Imputation:** Handle ~90% missing OSM height tags via **spatial neighbor interpolation** (k-NN/IDW from nearby tagged buildings, e.g., between two 6-story blocks → ~28 m).
4. **Satellite + Automated Foliage:** Drape ESRI World Imagery; segment canopy pixels to scatter instanced 3D trees at detected treetop positions.
5. **Hero-Radius Detail (`~1.5 km`):** Apply procedural sloped roofs, recessed windows with varied shutters, balconies, street furniture, and bespoke hero landmarks only within the active camera corridor/radius; keep outer city lean.
6. **Three.js Batching & Dual Runtime:**
   - Slice into `1 km × 1 km` spatial tiles; merge footprints into 1–2 `BufferGeometry` draw calls per tile with vertex attributes `aHeight`, `aBuildingCenter`, `aSeed`, `aDistrictId`.
   - Drive cinematic modes from one unified GLSL shader (`uRevealRadius`, `uScanY`/`uXrayMix`, `uThermalMix`, `uBlackoutRadius`/`uEmissivePower`).
   - Use `InstancedMesh` for rooftop beacons, traffic streaks, and toroidal rain (`uTimeScale=0` for freeze-frame).
   - Add 3-tier distance LOD (`Near` / `Farther` / `Far`), dynamic resolution scaling (`0.5–1.0` DPR), `WASD` Fly/Walk + `[1]`–`[8]`/`[T]` camera presets, and optional `window.seek(t)` Director Mode + georeferenced DMS HUD.

---

## Track D — Multi-Pass GLB Verification & Three.js MP4 Export

### 1. Headless GLB Multi-Pass Inspection (Blender 5.2)
```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\inspect_glb.py -- <input.glb> <out_dir> --all-passes
```
Available flags: `--zebra`, `--clay`, `--wireframe`, `--all-passes` (omit for original 4-view PBR + `spec.json`).

Check:
- `spec.json` reports `min_z ≈ 0.000`, valid hierarchy, triangle budget, and real PBR sockets (not placeholder flat values).
- `three_quarter_zebra.png`: smooth continuous highlight bands with zero unexpected pinching or kinks.
- `three_quarter_clay.png`: silhouette recognizable without textures; panel bevels and recesses legible via AO.
- `three_quarter_wireframe.png`: clean quad flow around arches/panels; no destructive boolean ngon soup.

### 2. Three.js Video Preview & Final Encode
1. Preview keyframes first (`node render_video.mjs --preview`), verify framing, bloom (`>= 2.75`), `anisotropy = 16`, `flipY = false`, and contact shadows.
2. Confirm `audio.wav` (`48 kHz` stereo, `-1.0 dBFS`) has the **exact** same duration as `scene.js` / `render_video.mjs`.
3. Render MP4 (`libx264`, `-crf 17`, `yuv420p`, `tv`, `bt709`, `aac 192k`, `+faststart`).
4. Verify with `ffprobe` and visually inspect frames extracted directly from the encoded MP4.

---

## Track E — CGI Animation, Multi-Pass Shadow Catcher & Green-Screen VFX

Use these reusable scripts (all verified on Blender 5.2.1 LTS + AMD Radeon 780M `HIP` and Three.js r178):

1. **Cycles HIP Shadow Catcher & Multi-Pass AOVs:**
   ```powershell
   & 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\cgi_multipass_render.py -- <input.glb> <out_dir> [--bg <plate.jpg>] --samples 24 --res 960x540
   ```
   Outputs `beauty_rgba.png` (transparent RGBA + shadow catcher), `ao.png` (`Ambient Occlusion` socket in Blender 5.2), `mist_depth.png`, and `comp_over_bg.png`.
2. **Headless Green-Screen Keying + Despill + Light-Wrap:**
   ```powershell
   & 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\vfx_compositor.py -- --demo --out <out_dir>
   ```
   Replace `--demo` with `--fg <greenscreen.png> --bg <bg.png>` for custom plates. Remember Blender 5.2 requires `compositing_node_group`, `NodeGroupOutput`, `interface.new_socket`, `ShaderNodeMix(data_type='RGBA')`, and `of.format.media_type = 'IMAGE'` before `file_format = 'PNG'`.
3. **Interactive Three.js Virtual Production Stage:**
   ```powershell
   python -m http.server 8088 --directory 'C:\Mirza Personal\3d-studio-lab'
   # Open http://localhost:8088/tools/three_greenscreen_stage/index.html
   ```
   Real-time YCbCr chroma-key + despill + light-wrap runs in perceptual sRGB (`pow(c, 1/2.2)`). Supports `.glb` swaps, video/image upload, webcam, `ShadowMaterial`, `[1–3]` camera presets, and deterministic `window.seek(t)`.
4. **Clay, MatCap, Pastel/Mint-Green Part-ID & Exploded Breakdown (`obsidian/21-Breakdown-Clay-MatCap-dan-Pass-CGI.md`):**
   ```powershell
   & 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\blender_cgi_breakdown.py -- <input.glb> <out_dir> --res 1280x720 --explode 0.35 --palette pastel
   python -m http.server 8089 --directory 'C:\Mirza Personal\3d-studio-lab'
   # Open http://localhost:8089/tools/cgi_breakdown_stage/index.html
   ```
   Generates `Wireframe`, `Zebra`, `Grey Clay + AO`, `Pastel/Mint Part-ID`, `Exploded`, `Final PBR`, and `06_breakdown_wipe.png` (5-band diagonal wipe) headlessly, or live in Three.js r178 with `window.seek(t)` and bbox-centered explode.
5. **Unified `clay2final` Production CLI & Web Studio (`README.md`):**
   ```powershell
   node cli/clay2final.mjs doctor
   node cli/clay2final.mjs catalog                                  # sync obsidian/22-Katalog-Model-3D-dan-Manajemen-Proyek.md
   node cli/clay2final.mjs init <slug> --template car-reel          # creates projects/<slug>/{reference,model,video,frame} + Obsidian note
   node cli/clay2final.mjs init <slug> --model skyline_r34          # reuse an existing cataloged .glb as project reference/asset
   node cli/clay2final.mjs studio
   node cli/clay2final.mjs render projects/<slug>/project.json --mode previs
   node cli/clay2final.mjs render projects/<slug>/project.json --mode final --clean-frames
   node cli/clay2final.mjs verify projects/<slug>/video/final.mp4
   node cli/clay2final.mjs clean [dir] [--all] [--apply] [--include-renders] [--include-drafts] # dry-run storage audit by default
   ```
