# Research Report: Code-Driven Procedural 3D Modeling (`bpy`), Open-Source Repos, and Free `.glb` Assets

---

## 1. Key Research Papers (2023–2026): LLM Procedural 3D Modeling & Visual Self-Refinement

| Paper | Venue / arXiv | Core Mechanism |
| :--- | :--- | :--- |
| **Infinite Photorealistic Worlds using Procedural Generation** *(Infinigen / Infinigen Indoors / Infinigen-Sim)* | CVPR 2023 (Princeton VL) | Fully procedural Blender (`bpy` + Geometry Nodes + Shader Nodes) asset & scene generator; includes a **node-to-Python transpiler** and constraint-based indoor/articulated layouts. |
| **3D-GPT: Procedural 3D Modeling with Large Language Models** | `arXiv:2310.12945` (Oct 2023) | Multi-agent decomposition (*Task Dispatch*, *Conceptualization*, *Modeling* agents) that enriches sparse prompts into structured procedural parameters for Blender. |
| **SceneCraft: An LLM Agent for Synthesizing 3D Scenes as Blender Code** | ICML 2024 (`arXiv:2403.01248`) | Translates text into scene-graph blueprints → numerical spatial constraints → Blender Python code; uses GPT-4V visual critique loops + **library learning** to accumulate reusable helper functions. |
| **BlenderAlchemy: Editing 3D Graphics with Vision-Language Models** | ECCV 2024 (`arXiv:2404.17672`) | Treats 3D editing (geometry, material nodes, lighting) as visual program search with an Edit Generator ($G$) and VLM State Evaluator ($V$), guided by text-to-image **"imagined" visual references**. |
| **Generating CAD Code with Vision-Language Models for 3D Designs** *(CADCodeVerify & CADPrompt)* | ICLR 2025 (`arXiv:2410.05340`) | Visual self-refinement loop for procedural CAD code (CadQuery): renders the 3D shape, generates **binary yes/no validation questions** from the prompt, answers them via VLM inspection, and feeds targeted fixes back to the coder LLM. |
| **BlenderGym: Benchmarking Foundational Model Systems for Graphics Editing** | CVPR 2025 (`arXiv:2504.01786`) | Benchmark of hundreds of Blender editing tasks (procedural geometry, materials, lighting, placement). Demonstrates **inference-time verification scaling**: shifting compute toward VLM visual verification yields large gains over pure generation. |
| **LL3M: Large Language 3D Modelers** | `arXiv:2508.08228` (Aug 2025) | Multi-agent Blender `bpy` system (planner, coder, debugger, visual critic) backed by **BlenderRAG** (official Blender API docs/examples). Explicitly targets **BMesh**, geometry modifiers, and shader nodes rather than raw primitives. |
| **MeshCoder: LLM-Powered Structured Mesh Code Generation from Point Clouds** | `arXiv:2508.14879` (Aug 2025) | Reconstructs 3D shapes into structured, editable Blender Python scripts decomposed into semantic parts using an expressive procedural API (**sweeps, lofting/bridging, booleans, bevels**). |

### Actionable Engineering Techniques Extracted from These Papers
1. **Curve/Sweep/Loft & BMesh over Primitive Stacking** *(MeshCoder, LL3M, Infinigen)*:
   - Avoid stacking raw cubes/cylinders for curved silhouettes (e.g., car bodies, robot armor). Use **2D Bézier/NURBS profile curves swept along spines**, **multi-section lofting (`bmesh.ops.bridge_loops`)**, **Subdivision Surface + Bevel + Solidify modifiers**, and **Boolean cutouts** for panel seams, wheel wells, and vents.
2. **Modular Semantic Decomposition & Library Learning** *(SceneCraft, LL3M, Infinigen)*:
   - Structure each asset as independent, parameterized Python builder functions per semantic sub-assembly (e.g., `build_chassis()`, `build_wheel_assembly()`, `build_cabin()`), each returning its object/collection and bounding box.
   - Maintain a reusable helper library (procedural PBR shaders, wheel/joint builders, bevel/smooth utilities) rather than regenerating boilerplate.
3. **Explicit Coordinate Grounding & Numeric Constraints** *(SceneCraft, Infinigen Indoors)*:
   - Define a single canonical dimension dictionary (e.g., `WHEELBASE`, `TRACK_WIDTH`, `GROUND_Z = 0.0`, `CHASSIS_CLEARANCE`) and compute every sub-part's placement parametrically from parent anchor points/bounding boxes—never hardcode disconnected magic numbers.
   - Enforce exact contact constraints (tires resting on `Z = 0`, wheels centered inside wheel arches with clearance, limbs anchored at joint pivots).
4. **Symmetry Enforcement**:
   - Model half-geometry or left-side sub-assemblies and apply Blender's `MIRROR` modifier (with `use_clip=True` on the centerline) or mirrored instancing (`x -> -x`) so bilateral parts (wheels, headlights, robot arms/legs) are guaranteed symmetric.
5. **Structured Multi-View Visual Critique & Binary Checklists** *(CADCodeVerify, BlenderAlchemy, BlenderGym)*:
   - Render standardized multi-view contact sheets (e.g., front-3/4, side profile, rear-3/4, top/front orthographic) on neutral studio lighting with a ground plane.
   - Pair renders with **binary verification questions** (e.g., *"Are all four wheels resting on the ground without intersecting the fenders?"*, *"Is the silhouette recognizable as a sports car from the side profile?"*) rather than vague open-ended critiques.
   - Optionally generate a 2D reference image ("imagined target" per *BlenderAlchemy*) to anchor proportions, silhouette, and material contrast.
6. **API Grounding / QA Gates** *(LL3M, Blender-MCP-Assembly-Skill)*:
   - Guard against `bpy` version drift (e.g., Blender 4.x `Principled BSDF` socket names, `use_auto_smooth` removal in 4.1+) and verify mesh topology/bounds programmatically after script execution (checking non-zero bounding box, manifold/normal orientation, no floating detached parts).

---

## 2. Useful Open-Source GitHub Repositories

### A. Code-Driven Blender 3D Modeling, MCP & Procedural Generation
* **`princeton-vl/infinigen`** — https://github.com/princeton-vl/infinigen (BSD-3-Clause)
  - Gold-standard procedural Blender Python codebase (`infinigen` package, node-to-Python transpiler, procedural materials, constraint layouts).
* **`ahujasid/blender-mcp`** *(also `ahujasid/mcp-for-blender`)* — https://github.com/ahujasid/blender-mcp (38k+ stars)
  - Canonical Model Context Protocol (MCP) bridge connecting LLM agents directly to a live Blender instance via socket add-on for `bpy` execution, scene inspection, and viewport capture.
* **`SpatiaOS/Procedura`** — https://github.com/SpatiaOS/Procedura
  - Agentic parametric/procedural 3D modeling framework for MCP agents; builds models part-by-part with shape validation and export.
* **`ProfRino/Blender-MCP-Assembly-Skill`** — https://github.com/ProfRino/Blender-MCP-Assembly-Skill
  - Hard-surface assembly guardrails/skills specifically targeting common LLM `bpy` geometry bugs (axis/rotation errors, overlapping primitives, broken hierarchies).
* **`MaverickChou/tokusatsu-blender-skill`** — https://github.com/MaverickChou/tokusatsu-blender-skill
  - Parameter-driven `bpy` generation, rigging, and QA gates tailored to armored characters, mechs, and robots.
* **`wrong-nebula/sculta`** — https://github.com/wrong-nebula/sculta
  - Lightweight code-first procedural 3D "recipe" engine for AI agents (cars, mechanical assets) with built-in measurement/validation loops and direct web/GLB export without requiring Blender.

### B. Three.js Headless Video Rendering
* **Remotion + `@remotion/three`** — https://github.com/remotion-dev/remotion
  - Official React Three Fiber integration (`<ThreeCanvas>`) for deterministic frame-by-frame headless Chrome rendering to MP4 (`npx remotion render ... --gl=angle`).
* **Vawe (`@vawe/cli`)** — https://vawe.dev
  - Lightweight HTML/Three.js-to-MP4 CLI that drives a `window.seek(t)` hook frame-by-frame and pipes directly to FFmpeg.
* **`webgl2video`** (GitHub) — CLI utility for driving Three.js/WebGL pages externally in Chromium to render high-res (up to 4K60) MP4s.
* **Custom Puppeteer/Playwright + FFmpeg pattern** (key gotchas):
  - **Never use `THREE.Clock` / `getDelta()` / `requestAnimationFrame`** for animation state; expose `window.seek(t)` where `t = frame / fps` and call `renderer.render(scene, camera)` synchronously per frame.
  - For glTF skeletal/keyframe animations, use `mixer.setTime(t)` instead of `mixer.update(delta)`.
  - Pass `--use-gl=angle --enable-webgl` to headless Chromium to ensure WebGL renders reliably without a black canvas.

---

## 3. Free, Open-License (CC0 / MIT / CC-BY) `.glb` Model Sources & Direct URLs

### A. Repositories & APIs
| Platform | License | Formats / API | Notes |
| :--- | :--- | :--- | :--- |
| **Khronos `glTF-Sample-Assets`** | Per-model (mostly **CC0** & **CC-BY 4.0**) | Direct raw `.glb` on GitHub | Reference PBR & rigged models; inspect per-folder `README.md` for exact license. |
| **Three.js Examples (`mrdoob/three.js`)** | MIT repo / per-model (CC0 / CC-BY) | Direct raw `.glb` on GitHub | Battle-tested with `GLTFLoader`, includes rigged robots and cars. |
| **Poly Haven API** | **100% CC0** | Open REST API (`https://api.polyhaven.com/assets`), no auth required; glTF/GLB | Photorealistic props, textures, and HDRIs (great for studio HDRI lighting in Three.js/Blender). |
| **Poly Pizza** | **CC0** & **CC-BY** (filterable) | REST API (`licence=CC0`, category filters) + direct `.glb` CDN (`https://static.poly.pizza/<uuid>.glb`) | Large catalog of stylized/low-poly cars, robots, and props (includes Quaternius packs). Free API key required. |
| **Kenney.nl** | **100% CC0** | Direct ZIP downloads (includes `.glb`/`.gltf`/`.fbx` depending on pack; e.g., *Car Kit*, *Space Kit*, *Factory Kit*) | Clean, cohesive low-poly kits; community GLB-only repacks also available on itch.io / 3D Valley. |
| **Quaternius** | **100% CC0** | Direct pack downloads at `quaternius.com` (`.glb`, `.fbx`, `.blend`) | Excellent rigged low-poly **Mechs/Robots**, Sci-Fi, and vehicle packs. |
| **Sketchfab Data & Download API** | Filterable (`license=cc0`, `cc-by`) | REST API (`GET /v3/search`, `GET /v3/models/{UID}/download`) → zipped glTF/USDZ | Largest selection, but requires Sketchfab account + OAuth2 / API token. |

### B. Direct Downloadable Car & Robot `.glb` URLs (Ready to Inspect)
* **Car — Khronos `ToyCar.glb` (CC0 1.0 Public Domain)**
  - `https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/ToyCar/glTF-Binary/ToyCar.glb`
  - *Details:* Clean stylized car with PBR clearcoat, transmission, and sheen extensions.
* **Car/Truck — Khronos `CesiumMilkTruck.glb` (CC-BY 4.0, © Cesium)**
  - `https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CesiumMilkTruck/glTF-Binary/CesiumMilkTruck.glb`
  - *Details:* Multi-node animated truck with spinning wheels.
* **Car — Three.js `ferrari.glb` (Three.js example asset; check repo credits before commercial redistribution)**
  - `https://raw.githubusercontent.com/mrdoob/three.js/master/examples/models/gltf/ferrari.glb`
  - *Details:* Detailed sports car mesh with separate wheel nodes, glass, body, and interior materials—great reference for inspecting car mesh hierarchy & PBR setup.
* **Robot — Three.js `RobotExpressive.glb` (CC0, Tomás Laulhé / Quaternius-style Three.js example)**
  - `https://raw.githubusercontent.com/mrdoob/three.js/master/examples/models/gltf/RobotExpressive/RobotExpressive.glb`
  - *Details:* Rigged expressive robot with multiple skeletal animation clips (Idle, Walking, Running, Dance, Wave, etc.) and morph targets.
* **Robot — Khronos `BrainStem.glb` (Note: Smith Micro / Poser EULA — inspect-only / non-CC0)**
  - `https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Models/master/2.0/BrainStem/glTF-Binary/BrainStem.glb`
  - *Details:* Articulated mechanical robot with skinning and animation; useful as a structural reference, though **not CC0**.

---

## 4. GLB Study Verification Results

Verified locally using headless **Blender 5.2.1 LTS** (`BLENDER_EEVEE`) and [inspect_glb.py](file:///C:/Mirza%20Personal/3d-studio-lab/tools/inspect_glb.py) (`ortho_scale` padding `1.45x`, backward-compatible CLI `<input.glb> <output_dir>`).

All three reference assets downloaded cleanly to `references/`:
- `ferrari.glb` — `1,681,572` bytes (**studied** → `references/study_ferrari/`)
- `RobotExpressive.glb` — `463,988` bytes (**studied** → `references/study_robot/`)
- `ToyCar.glb` — `5,422,412` bytes (downloaded as fallback; not needed because `ferrari.glb` decoded natively via Blender 5.2's built-in `DracoDecoder`)

### A. Summary Comparison

| Metric | `ferrari.glb` | `RobotExpressive.glb` |
| :--- | :--- | :--- |
| **File Size** | 1,681,572 bytes (Draco-compressed) | 463,988 bytes (uncompressed) |
| **Objects / Meshes** | 58 objects / 51 meshes | 32 objects / 15 meshes (14 character + 1 stray `Icosphere`) |
| **Vertices / Edges / Triangles** | 337,834 / 674,953 / 358,788 | 7,256 / 8,578 / 3,314 |
| **Materials** | 17 (all 2-node Principled BSDF, untextured) | 3 (all 2-node Principled BSDF, untextured) |
| **World BBox Size (X × Y × Z)** | `2.25712 × 4.53359 × 1.23589` m | `3.09945 × 2.79111 × 5.02659` (incl. `Icosphere`) |
| **World BBox Min → Max Z** | `-0.00000 → 1.23589` m (grounded) | `-1.00000 → 4.02659` (`Foot.L.min.z = 0.00024` excl. `Icosphere`) |
| **Proportions (`W:H` / `D:H` / `W:D`)** | `1.8263` / `3.6683` / `0.4979` | `0.6166` / `0.5553` / `1.1105` |
| **Normalized XYZ** | `[0.4979, 1.0, 0.2726]` | `[0.6166, 0.5553, 1.0]` |
| **Import Status** | Exit `0` (built-in `DracoDecoder`; benign accessor count mismatch warnings updated automatically) | Exit `0` (0.14s, zero import warnings) |

### B. Node Hierarchies & Derived Proportions

**`ferrari.glb` (Vehicle Hierarchy Blueprint)**
- `RootNode` splits cleanly into:
  - `main` (`EMPTY`) → 20 material-grouped sub-meshes (`body`, `chrome`, `glass`, `grills`, `lights`, `lights_red`, `leds`, `brakes`, `carbon fibre`, `carbon_fibre_trim`, `carpet`, `interior_dark`, `interior_light`, `leather`, `metal`, `plastic_gray`, `trim`, `blue`, `wipers`, `yellow_trim`).
  - `steering_wheel` (`EMPTY`) → 7 sub-meshes (`steering_carbon`, `steering_centre`, `steering_column`, `steering_leather`, `steering_metal`, `steering_red_lights`, `steering_trim`).
  - **4 independent wheel assemblies** (`wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`), each containing 6 children (`tire`, `wheel`, `rim_*`, `centre`, `brake`, `nuts`) — ideal for independent rolling and front-wheel steering animation.
- **Measured vehicle dimensions** (meters):
  - Wheelbase (avg Y span): **`2.6505` m** (`wheel_fl/fr` at `Y ≈ +1.155`, `wheel_rl/rr` at `Y ≈ -1.496`)
  - Front track / Rear track (X span): **`1.6713` m** / **`1.6457` m**
  - Tire diameter: **`0.7161` m** (`center Z ≈ 0.3587` m); tire width **`0.2474` m** front / **`0.2722` m** rear
  - Rim diameter: **`0.5641` m** (~78.8% of tire OD)
  - Body ground clearance (`body.min.z`): **`0.1603` m**
- **Top triangle-budget meshes:** `body` (80,566 tris), `interior_light` (52,534), `leather` (21,960), `interior_dark` (19,939), `chrome` (18,568), `brakes` (14,172), `plastic_gray` (13,920), `lights_red` (12,020), `carbon_fibre_trim` (9,756), and 4 wheels (`wheel*`, 9,120 each).

**`RobotExpressive.glb` (Rigged Character Hierarchy Blueprint)**
- `RootNode` → `RobotArmature` with 29 children:
  - **14 skinned mesh parts:** `Torso` (870 tris), `Head` (810), `Hand.L`/`Hand.R` (272 each), `LowerLeg.L`/`LowerLeg.R` (146 each), `Shoulder.L`/`Shoulder.R` (122 each), `Arm.L`/`Arm.R` (108 / 106), `Leg.L`/`Leg.R` (98 each), `Foot.L`/`Foot.R` (32 each).
  - **15 `*_end` Empty tip markers** (finger tips, `Head_end`, `LowerLeg.*_end`, `Foot.*_end`, `PoleTarget.L/R_end`).
- **Stray import artifact:** unparented `Icosphere` (`42` verts, `80` tris, size `1.902 × 2.0 × 2.0`, no material) sits at world origin (`Z = [-1.0, +1.0]`), which pushes the studio floor to `Z = -1.002` and makes the robot appear elevated in `three_quarter.png`. In `side.png`, the unposed static import state shows `Foot.L` at `Z = [0.000, 0.250]` separated by a gap below `LowerLeg.L` (`Z = [0.610, 1.411]`).

### C. PBR Material Findings

- **`ferrari.glb` (17 untextured materials):** Every imported `Principled BSDF` carries uniform placeholder values (`Metallic = 0.2`, `Roughness = 0.8`, `Coat Weight = 0.0`, `Coat Roughness = 0.03`, `IOR = 1.5`, `Alpha = 1.0`, `Emission Strength = 0.0`, zero linked textures) because the Three.js demo overrides paint, metal, and transmissive glass materials at runtime in JS. Representative base colors: `Body_Color` (`[0.60784, 0.01961, 0.02745]`), `Tires` (`[0.03922, 0.03922, 0.03922]`), `metal_chrome` (`[0.78431, 0.78431, 0.78431]`), `Ferrari_Yellow` (`[0.97255, 0.8, 0.0]`), `Taillight_Glass` (`[0.72941, 0.0, 0.0]`). Note mismatched raw mesh-to-material names (`interior_light` → `Interior_dark`, `interior_dark` → `Interior_light`, `brakes` → `Taillight_Glass`).
- **`RobotExpressive.glb` (3 untextured materials):** Flat-shaded low-poly look driven purely by 3 solid albedo colors with identical matte parameters (`Metallic = 0.1`, `Roughness = 0.9`, `Coat Weight = 0.0`, `IOR = 1.5`, `Alpha = 1.0`, `Emission Strength = 0.0`, zero linked textures): `Main` ochre-orange (`[0.59033, 0.29131, 0.03834]`), `Grey` (`[0.37376, 0.3713, 0.33497]`), `Black` (`[0.04624, 0.04624, 0.04624]`).

### D. Visual Inspection Notes & Study Outputs

- **Ferrari renders:** Clean framing with zero cropping at `1.45x` ortho padding. `side.png` shows accurate low-slung sports car silhouette, proportional 5-spoke rims inside wheel arches with visible brake rotors/rear spring, and recessed cockpit. Note glTF orientation places the car front toward `+Y`, so `three_quarter.png` captures a rear-right 3/4 view (showing triple exhaust, diffuser, taillights, and interior steering wheel).
  - [spec.json](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_ferrari/spec.json) · [front.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_ferrari/front.png) · [side.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_ferrari/side.png) · [rear.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_ferrari/rear.png) · [three_quarter.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_ferrari/three_quarter.png)
- **Robot renders:** Clean framing at `1.45x` ortho padding, faceted low-poly shading with rivets/eyebrows/clawed hands clearly legible in `three_quarter.png`. `side.png` exposes the detached rest-pose foot gap and stray `Icosphere` floor offset noted above — valuable reminders to filter non-geometry helper objects and verify contact constraints numerically.
  - [spec.json](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_robot/spec.json) · [front.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_robot/front.png) · [side.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_robot/side.png) · [rear.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_robot/rear.png) · [three_quarter.png](file:///C:/Mirza%20Personal/3d-studio-lab/references/study_robot/three_quarter.png)

### E. Key Takeaways for Procedural Builders (`models/walle`, `models/skyline_r34`)

1. **Author real PBR materials at export** — do not rely on runtime JS overrides like `ferrari.glb` does; encode proper `Metallic`, `Roughness`, `Coat Weight` (car clearcoat), `Alpha`/transmission (glass), and `Emission` directly in Blender's `Principled BSDF`.
2. **Isolate articulated sub-assemblies as parented empties** — replicate Ferrari's `wheel_fl/fr/rl/rr` pivot pattern (separate tire, rim, hub, caliper/brake) for spinning/steering, and keep robot limbs pivoted cleanly with zero `Icosphere`-style stray meshes.
3. **Orient forward consistently (`-Y` vs `+Y`)** — document asset facing axis explicitly so `front.png` and `three_quarter.png` always match expectations.
4. **Filter bone-shape / non-renderable meshes** before computing global bounding boxes or ground planes.
5. **Blender 5.2 deprecation note:** Even *reading* `mat.use_nodes` / `world.use_nodes` emits Blender 6.0 `DeprecationWarning`s on Blender 5.2.1 LTS (assignment guards alone only suppress redundant writes).

---

## 5. Empirical Video Case Studies (Dec 2026): Class-A Automotive, Scene Prompting & Real-World 3D Cities

Detailed Indonesian breakdowns and contact sheets are stored in [`obsidian/17-Bedah-5-Video-Referensi-3D-AI.md`](file:///C:/Mirza%20Personal/3d-studio-lab/obsidian/17-Bedah-5-Video-Referensi-3D-AI.md) and operationalized in [`obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md`](file:///C:/Mirza%20Personal/3d-studio-lab/obsidian/18-Playbook-Prompt-dan-Pipeline-v2.md).

| # | Case Study | Stack / Telemetry | Key Engineering Lesson |
| :-: | :--- | :--- | :--- |
| 1 | **Porsche 911 GT3 RS (992): Opus 5.5 vs 5.6** | Procedural Blender (5-step vs 8-step) | Monolithic 45k-vertex loft + destructive Booleans bake in lumpy normals and zero shut lines (`models/skyline_r34/build_r34.py` anti-pattern). Replace with **Multi-View Camera Solve → Feature Curves → Low-Poly Quad Control Cage → SubD + Zebra Continuity QA → Guide-Preserving Panel Split → Hollow Vents + Internals → Calibrated PBR**. |
| 2 | **Desert Nomad: First vs Final Prompt** | `Opus 5.6 + Blender` (5-pass wipe) | Same model/engine; prompt structure drives the jump from blockout to film frame. Prescribe **4-layer staging** (FG micro-relief/props, MG kitbash anchor, BG monumental silhouette, low-angle backlit atmosphere + cloth physics/dust/AgX glare) and verify via **Wireframe → Clay/AO → Direct PBR → Volumetric** passes. |
| 3 | **Koenigsegg One:1 1v1** | `6.3 Astra ULTRA` (`125,922` tok, `23m16s`, `$47.94`) vs `Opus 5.6 MAX` (`2,543,276` tok, `6h13m28s`, `$131.24`) | 20.2× token investment yields 7 micro-engineering differentiators: cut-through hollow vents with real mechanical backing, physical beveled panel shut lines, clearcoated UV-aligned 2×2 twill carbon, multi-layer lamp/engine enclosures, hero wheel/brake/actuator hardware, Class-A continuous seams, and smooth softbox highlight ribbons. Decompose hero builds into **per-subassembly close-up feedback loops**. |
| 4 | **Jakarta 3D City** | `Claude Opus 5.6 + three.js + OpenStreetMap + Remotion + ElevenLabs` (`62.3s`, `48,378` buildings) | Deterministic frame-driven short film (zero interactive GUI) featuring georeferenced HUD (`WGS84 DMS`, `ALT`/`DEPTH` auto-switch, compass tape, `RX` cipher subtitles), **4 unified city shader modes** (Bundaran HI radial reveal, Melawai thermal contour map, SCBD vertical floor-slice X-Ray, Kota Tua blackout), half-res wet planar reflections, freezable 9k-drop rain, and a 3-stage MRT subway tunnel (operational / TBM ribs / CAD wireframe). |
| 5 | **Walkable 3D City: Rome & Florence** | `Claude Code + Blender + Three.js` (`70,368` Rome bldgs, `29,270` trees, `5,716` hero bldgs in `1.5 km`, `6.4M` tris, `~96h` Claude / `2.5h` human / `~$29`; Florence `27,898` bldgs in `6s`) | Coordinate-parameterized 6-step city builder: **NASA DEM + OSM → extrude → neighbor height interpolation (fixes ~90% untagged footprints) → ESRI World Imagery canopy tree detection → hero-radius procedural detail → tiled Three.js runtime with 3-tier LOD, dynamic resolution scaling, `WASD` Fly/Walk + `[1]`–`[8]`/`[T]` presets**. *(Note: despite `#skill` in the filename, no `SKILL.md`, CLI, MCP config, or source code was displayed on screen.)* |

**Tooling operationalized in `3d-studio-lab`:**
- Upgraded [`tools/inspect_glb.py`](file:///C:/Mirza%20Personal/3d-studio-lab/tools/inspect_glb.py) with `--zebra`, `--clay`, `--wireframe`, and `--all-passes` diagnostic modes (backward-compatible default preserved).
- Added [`AGENTS.md`](file:///C:/Mirza%20Personal/3d-studio-lab/AGENTS.md) and [`.claude/skills/3d-studio-pipeline/SKILL.md`](file:///C:/Mirza%20Personal/3d-studio-lab/.claude/skills/3d-studio-pipeline/SKILL.md) to codify reusable agent workflows across vehicles, 4-layer scenes, dual-mode OSM cities, and deterministic MP4 exports.
