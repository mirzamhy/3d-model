# clay2final

**Open-source, zero-dependency 3D Animation Production Pipeline & Web Studio** — from **Planning** and **Previs Clay Playblasts** to **Class-A Multi-Pass QA** and **Deterministic H.264/BT.709 MP4** using **Blender 5.2**, **Three.js r178**, and **FFmpeg**.

[![License: MIT](https://img.shields.io/badge/License-MIT-4be39c.svg)](./LICENSE)
[![Three.js](https://img.shields.io/badge/Three.js-r178-black.svg)](https://threejs.org)
[![Blender](https://img.shields.io/badge/Blender-5.2%20LTS-f5792a.svg)](https://www.blender.org)
[![Node.js](https://img.shields.io/badge/Node.js-20%2B-3c873a.svg)](https://nodejs.org)

![clay2final Web Studio Showcase](./docs/assets/clay2final_hero.jpg)

---

## Why `clay2final`?

Full PBR + volumetric CGI renders are slow to iterate on. Professional animation studios solve this by separating **story/camera approval** from **detail & shading** using a single timeline contract (`project.json`):

```mermaid
flowchart LR
    A["1. Plan & Beat Sheet<br/>(project.json)"] --> B["2. Previs Playblast<br/>(1:1 Proxy Clay + Burn-In, 50% res)"]
    B -->|"Fast timing / camera fixes"| A
    B -->|"Camera Lock"| C["3. Asset Swap & QA<br/>(Wireframe / Zebra / Clay / Part-ID)"]
    C --> D["4. Final Production Render<br/>(Deterministic MP4 + 48 kHz Audio)"]
    D --> E["5. Automated Verify<br/>(ffprobe BT.709 / tv / yuv420p)"]
```

| Stage | Flag | What You See | Purpose |
| :--- | :--- | :--- | :--- |
| **Previs** | `--mode previs` | 1:1 meter **Mint Proxy** + wireframe bbox + cinema burn-in HUD at 50% resolution | Lock framing, shot duration & pacing in seconds |
| **Clay / QA** | `--mode clay` | `Wireframe`, `Zebra`, `Grey Clay+AO`, `Pastel / Mint Part-ID`, `MatCap`, `Exploded`, `5-Band Wipe` | Verify silhouette, panel separation & curvature before lookdev |
| **Final** | `--mode final` | Full-res PBR asset + studio softbox lighting + deterministic frame stepping (`window.seek(t)`) | Clean master H.264/AAC MP4 (`yuv420p`, `tv`, `bt709`) |

---

## Quick Start (Zero `npm install` Required)

### 1. Check Local Runtimes
```bash
node cli/clay2final.mjs doctor
```

### 2. Launch the Interactive Web Studio
```bash
node cli/clay2final.mjs studio
# Open http://127.0.0.1:8080/studio/
```
Inside the Web Studio you can:
- Switch live between **Timeline**, **Previs Proxy**, **Clay / Breakdown**, and **Final PBR**
- Drag-and-drop any local **`.glb`** model or **`project.json`** directly onto the viewport
- Inspect **7 real-time diagnostic shaders**: `Wireframe`, `Zebra`, `Grey Clay`, `Pastel Part-ID`, `Mint-Green Clay`, `MatCap Sculpt`, `Final PBR`
- Drag **Wipe Position**, **Diagonal Tilt**, and **Explode Parts (0–100%)**
- Edit shots, orbit freely, click **Capture Cam Start / End**, export **`project.json`**, or record a quick **WebM** right in the browser

### 3. Scaffold a New Project
```bash
# Bare project name scaffolds under projects/<slug>/ and syncs an Obsidian project note
node cli/clay2final.mjs init my-short --template car-reel
# Templates: car-reel | character-shot | city-flythrough

# Reuse an existing 3D model from the catalog (ID or local .glb path)
node cli/clay2final.mjs init r34-drift --model skyline_r34
```
Each project uses a clean 4-folder layout:
- `reference/` — Reference photos, blueprints, `reference.md` (keep)
- `model/` — Blender scripts (`build_proxy.py`, `build_hero.py`), exported `.glb` files (keep)
- `video/` — `audio/make_audio.py` and rendered MP4s (keep `final.mp4`)
- `frame/` — Disposable `--preview` keyframes & `storyboard.html` (safe to prune)

### 4. Manage Storage & Obsidian 3D Model Catalog
```bash
# Scan all .glb assets, geometry metadata & disk usage -> obsidian/22-Katalog-Model-3D-dan-Manajemen-Proyek.md
node cli/clay2final.mjs catalog
node cli/clay2final.mjs catalog --json   # read-only JSON export

# Safe dry-run storage audit (NEVER deletes without --apply; repo root requires --all)
node cli/clay2final.mjs clean
node cli/clay2final.mjs clean projects/my-short --apply
node cli/clay2final.mjs clean projects/my-short --apply --include-drafts
node cli/clay2final.mjs clean --all --apply --include-renders   # includes expensive Blender frames/
```

### 5. Run the Full Production Pipeline
```bash
# Fast 50%-res Previs Clay playblast with burn-in HUD (-> video/previs.mp4)
node cli/clay2final.mjs render projects/my-short/project.json --mode previs

# Headless Blender 5.2 GLB QA (Wireframe, Zebra, Clay + spec.json)
node cli/clay2final.mjs inspect references/ToyCar.glb --all-passes

# Headless Blender 5.2 6-Pass + Exploded + 5-Band Diagonal Wipe
node cli/clay2final.mjs breakdown references/ToyCar.glb --palette mint --explode 0.35

# Master Final MP4 (pipes directly to FFmpeg, auto-cleans preview frames with --clean-frames)
node cli/clay2final.mjs render projects/my-short/project.json --mode final --clean-frames
node cli/clay2final.mjs verify projects/my-short/video/final.mp4
```

---

## Deploy the Web Studio (Portfolio Demo)

`studio/` is 100% static with relative paths and vendored Three.js r178 — zero bundler or build step needed.

- **GitHub Pages (included):** Push to `main` and enable **Settings → Pages → Source: GitHub Actions**. [`.github/workflows/deploy-pages.yml`](./.github/workflows/deploy-pages.yml) assembles a clean CC0-only `_site/` bundle automatically (`ToyCar.glb` + `RobotExpressive.glb`).
- **Vercel (included):** Import the repo — [`vercel.json`](./vercel.json) redirects `/` → `/studio/` and sets proper `.glb`/`.wasm` headers.

---

## Repository Layout

```text
clay2final/
├── cli/
│   ├── clay2final.mjs              # Zero-dependency CLI (doctor, init, studio, inspect, breakdown, render, verify, clean, catalog)
│   └── obsidian_bridge.mjs         # GLB header/mesh cataloger, 3-tier storage auditor & Obsidian vault sync
├── projects/<slug>/                # Standardized video projects (reference/, model/, video/, frame/)
├── studio/                         # Deployable Three.js r178 Web Studio (Plan, Look/Clay, Produce/CLI, NLE timeline)
├── schemas/project.schema.json     # Single-source JSON Schema contract for shots, cameras, assets & audio
├── examples/showcase-reel/         # Ready-to-run CC0 showcase project + Blender proxy/hero starters + audio synth
├── tools/
│   ├── inspect_glb.py              # Headless Blender 5.2 GLB QA (--zebra, --clay, --wireframe, --all-passes)
│   ├── blender_cgi_breakdown.py    # Headless Blender 5.2 6-pass + exploded + 5-band diagonal wipe renderer
│   ├── cgi_multipass_render.py     # Headless Blender 5.2 Cycles (HIP GPU) shadow catcher & AOV multi-pass
│   ├── vfx_compositor.py           # Headless Blender 5.2 green-screen keying, despill & light-wrap compositor
│   ├── cgi_breakdown_stage/        # Standalone real-time Three.js clay/explode/wipe viewer
│   └── three_greenscreen_stage/    # Standalone real-time Three.js virtual production green-screen stage
├── .claude/skills/3d-studio-pipeline/SKILL.md   # Reusable AI agent workflow skill
├── AGENTS.md                       # Engineering guidelines for coding agents
├── .github/workflows/              # CI syntax/schema checks + GitHub Pages deploy
├── LICENSE                         # MIT License (Mirza Muhyidin)
└── THIRD_PARTY_NOTICES.md          # Vendored library & CC0 sample asset attributions
```

---

## AI Agent Ready (`AGENTS.md` + `SKILL.md`)

Point Claude Code, Antigravity, or compatible coding agents at this repo — [`AGENTS.md`](./AGENTS.md) and [`.claude/skills/3d-studio-pipeline/SKILL.md`](./.claude/skills/3d-studio-pipeline/SKILL.md) encode coordinate/pivot contracts, Blender 5.2 Compositor API rules, Class-A automotive modeling, 4-layer environment briefs, Dual-Mode OSM city architecture, and multi-pass QA gates.

---

## License

Released under the **[MIT License](./LICENSE)** — Copyright (c) 2026 **Mirza Muhyidin (`mirzamhy`)**.
You are free to use, modify, fork, and deploy this pipeline commercially or personally with attribution. See [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) for vendored Three.js and CC0 sample asset credits.
