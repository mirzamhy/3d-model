# AGENTS.md — 3d-studio-lab

Engineering handbook for AI agents working in `C:\Mirza Personal\3d-studio-lab`. Follow these conventions for procedural 3D modeling, scene prompting, OSM/GIS city generation, Three.js video reels, and Obsidian vault documentation.

## 1. Environment & Repo Layout
- **Blender:** `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` (Blender 5.2 LTS). Run headless with `--factory-startup -b --python <script.py> -- ...`.
- **Three.js:** Vendored r178 under `vendor/three/`. Do not point scripts at external folders or CDNs.
- **Shell:** Windows PowerShell 5.1 (never use `&&`/`||`; chain with `;` and check `$LASTEXITCODE`).
- **Key directories:**
  - `models/` — procedural Blender asset builders (`skyline_r34`, `rb20`, `rb33_verstappen`, `w11_hamilton`, `walle`)
  - `juanda-airport/`, `video-skyline/`, `final-lap/`, `dan-cooper/` — project scenes, audio DSP, and MP4 reels
  - `cli/clay2final.mjs` & `cli/obsidian_bridge.mjs` — zero-dependency CLI (`doctor`, `init`, `studio`, `inspect`, `breakdown`, `render`, `verify`, `clean`, `catalog`) + GLB cataloger / storage auditor / Obsidian sync
  - `projects/<slug>/` — standardized video projects (`reference/`, `model/`, `video/audio/`, `frame/`, `project.json`, `README.md`)
  - `studio/` — deployable Three.js r178 Web Studio (relative paths, CC0 defaults, NLE timeline, drag-and-drop `.glb`/`.json`)
  - `schemas/project.schema.json` & `examples/showcase-reel/` — single-source timeline contract + starter scripts
  - `tools/` — reusable utilities (`inspect_glb.py`, `blender_cgi_breakdown.py`, `cgi_breakdown_stage/`, `cgi_multipass_render.py`, `vfx_compositor.py`, `three_greenscreen_stage/`, `galeri-gaya/`)
  - `references/` — sample GLBs (`ferrari.glb`, `RobotExpressive.glb`, `ToyCar.glb`) and inspection studies
  - `obsidian/` — Indonesian knowledge base (`00`–`22`, `notes/`, `referensi/`, `templates/`, `attachments/`)
  - `docs/RESEARCH.md` — English research report & empirical video case studies
  - `.claude/skills/3d-studio-pipeline/SKILL.md` — workflow skill selector

> **Safety Rule:** Never overwrite or delete existing final `.glb`/`.mp4` assets or commit to git unless explicitly requested.

## 2. Canonical Contracts (Units, Axes, Pivots, Color, Export)
- **Scale & Ground:** `1 unit = 1 meter`. Grounded assets rest exactly at `Z_min = 0.000 m` in Blender.
- **Pivots:** Isolate moving sub-assemblies as parented empties/nodes (e.g., `Wheel_FL/FR/RL/RR` separate from stationary `Brake_Calipers`; aircraft origin at MLG axle; rotating radars/beacons at vertical axis).
- **Axis Conversion (`export_yup=True`):**
  - Blender Z-up `(X, Y, Z)` → glTF / Three.js Y-up `(X, Z, -Y)`
  - Forward `+Y` → `-Z` · Back `-Y` → `+Z` · Up `+Z` → `+Y`
- **Three.js GLB Texture Rules:**
  - Set `anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy())` on imported GLB maps.
  - When swapping `.map` on a cloned GLB mesh, clone the material first (`o.material = o.material.clone()`) and set `tex.flipY = false`.
- **Color Management & Post:**
  - Blender: `AgX` (or `Khronos PBR Neutral` for color-accurate livery matching). Do not write `mat.use_nodes = True` unconditionally on Blender 5.2 (avoid 6.0 deprecation noise).
  - Blender 5.2 Compositor API (breaking change vs 4.x): use `scene.compositing_node_group` + `NodeGroupOutput` + `ng.interface.new_socket(..., 'NodeSocketColor')` + `ShaderNodeMix(data_type='RGBA')` + `CompositorNodeOutputFile` (`of.format.media_type = 'IMAGE'` before `file_format = 'PNG'`, then `directory`, `file_name`, `file_output_items.new('RGBA', name)`). Render Layers AO socket name is `'Ambient Occlusion'`. On AMD Radeon 780M Cycles GPU, enable ONLY `d.type == 'HIP'` (not ZLUDA `CUDA` or `CPU`).
  - Three.js HDR composite: `HalfFloatType` targets, `UnrealBloomPass` threshold `>= 2.75`, ACES Filmic / Neutral tone mapping.
- **Video Encoding (`window.seek(t)`):**
  - Deterministic frame state from `t = frame / fps` (never `THREE.Clock`, `getDelta()`, or `requestAnimationFrame`).
  - FFmpeg H.264: `libx264`, `-crf 17`, `yuv420p`, limited range `tv`, `bt709`, `aac 192k` from 48 kHz stereo `audio.wav` with **exact matching duration**.

## 3. Standard Pipelines (v2 — Learned from 5 Video Case Studies)
See `obsidian/17-Bedah-5-Video-Referensi-3D-AI.md` and `obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md`.

1. **Class-A Hard-Surface / Automotive (8-Stage Pipeline — NO Loft+Boolean on Hero Shells):**
   - Never generate a 45k-vertex monolithic loft + destructive Boolean cutters for curved hero cars (causes lumpy normals and missing shut lines).
   - Required flow: `1. Measure (multi-view camera solve / PnP / landmark table)` → `2. 3D Feature Curves` → `3. Low-Poly All-Quad Control Cage` → `4. SubD + Zebra Continuity Gate` → `5. Cut Panels Along Real Shut Lines (guide-preserving normals, solidify, bevel)` → `6. Hollow Cut-Through Vents + Mechanical Internals` → `7. Modular Sub-Assemblies (chassis, cabin, brakes, wheels, lamps, aero)` → `8. Calibrated PBR + Softbox Cyclorama`.
2. **Cinematic Environment Briefs (4-Layer Staging + 5-Pass QA):**
   - Never prompt "subject on empty ground." Specify: **FG** framing props & micro-displacement, **MG** narrative anchor/kitbash massing, **BG** monumental silhouette for aerial haze, and **Atmosphere/Secondary Motion** (low-angle rim light, volumetric fog/dust, cloth physics + tattered hems, AgX glare).
   - Verify geometry and shaders independently across 5 passes: `Wireframe`, `Clay/AO+Cavity`, `Direct PBR (no fog)`, `Volumetric Beauty` (+ `Zebra` for hard-surface).
3. **Hero Micro-Engineering (7 Standards & Per-Subassembly Loops):**
   - Cut-through hollow vents/grilles with real internals behind them; physical beveled panel shut lines; clearcoated directional 2×2 twill carbon (`Coat Weight = 1.0`); multi-layer transparent enclosures (lamps, glass engine bay, cabin); hero wheel/brake/actuator jewelry; continuous Class-A curvature across seams; smooth softbox studio highlight ribbons.
   - Iterate **per sub-assembly** (headlight closeup → wheel/brake → louvers/intake → rear mesh/exhaust → cabin → full turntable) rather than single monolithic retries.
4. **Dual-Mode Real-World 3D City (OSM + NASA DEM + ESRI + Three.js):**
   - Offline prep parameterized by `(lat0, lon0)`: NASA DEM terrain → Overpass/PBF OSM footprints/roads/rivers/parks → equirectangular metric projection + inverse DMS → spatial neighbor height interpolation (fixes ~90% untagged OSM buildings) → ESRI World Imagery canopy detection for 3D trees → hero-radius (`~1.5 km`) procedural architectural detailing.
   - Real-time Three.js runtime: `1 km × 1 km` spatial tiles, merged `BufferGeometry` (~25 draw calls for 48k+ buildings) with `aHeight`, `aBuildingCenter`, `aSeed`, `aDistrictId`, unified multi-mode GLSL shader (radial reveal, floor-slice X-Ray, thermal density, blackout), 3-tier distance LOD, dynamic resolution scaling (`0.5–1.0` DPR), `WASD` Fly/Walk + camera presets (`[1]`–`[8]`, `[T]`), and deterministic `window.seek(t)` Director Mode.
5. **CGI Animation, Shadow-Catcher Multi-Pass & Green-Screen VFX (`obsidian/19-Alur-Produksi-CGI-VFX-Blender-ThreeJS.md`):**
   - Use `tools/cgi_multipass_render.py` for Cycles `HIP` shadow-catcher RGBA + `Ambient Occlusion` + `Mist` AOV passes + background compositing.
   - Use `tools/vfx_compositor.py` for headless green-screen keying (`CompositorNodeKeying` → `CompositorNodeColorSpill` → Light-Wrap → `AlphaOver` → `Bloom`).
   - Use `tools/three_greenscreen_stage/` for interactive real-time Three.js r178 green-screen preview (always perform YCbCr/green-excess keying in perceptual sRGB `pow(c, 1/2.2)`, not linear space!).
   - Use `tools/blender_cgi_breakdown.py` and `tools/cgi_breakdown_stage/` (`obsidian/21-Breakdown-Clay-MatCap-dan-Pass-CGI.md`) for clay/MatCap/pastel & mint-green object-ID, exploded-assembly, and 5-band diagonal wipe breakdowns.

## 4. Mandatory Verification Gates
- **GLB / Blender Assets:**
  ```powershell
  & 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\inspect_glb.py -- <input.glb> <out_dir> --all-passes
  ```
  Inspect `spec.json` (`min_z`, tris, PBR sockets) and visually review `three_quarter.png`, `three_quarter_zebra.png`, `three_quarter_clay.png`, and `three_quarter_wireframe.png`.
- **Project Pipeline (`clay2final` CLI):** Use `node cli/clay2final.mjs init <slug> [--model <id>] [--force]` for standardized `reference/model/video/frame/` projects (overwrite-protected; `--force` backs up first), `render <project.json> --mode previs|clay|final [--clean-frames]` (atomic `.tmp.mp4` rename + pre-flight GLB check), `verify <video.mp4>`, `clean [dir] [--all] [--apply] [--include-renders] [--include-drafts]` (dry-run default, protects `reference/`, `model/`, `final*.mp4`, `.c2fkeep`, comparison sheets, and unreferenced WAVs), and `catalog` (`--json` read-only by default).

## 5. Obsidian Vault Conventions
- Write Obsidian notes (`obsidian/`) in **Indonesian** with technical English terms italicized where helpful.
- Use YAML frontmatter (`title`, `tags`, `created: YYYY-MM-DD`), shortest-path wikilinks (`[[...]]`), embeds (`![[attachments/...]]`), and `file:///` links for workspace source files.
- Keep numbered root notes sequential (currently `00`–`22`; next free slot: `23`). Put reference sheets in `obsidian/referensi/Ref-<Name>.md`, project notes in `obsidian/notes/Proyek-<Slug>.md`, and templates in `obsidian/templates/`.
