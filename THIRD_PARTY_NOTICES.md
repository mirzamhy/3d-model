# Third-Party Notices

`clay2final` itself is released under the [MIT License](./LICENSE) by **Mirza Muhyidin (mirzamhy)**.
This repository also redistributes or interoperates with the following third-party components and external tools:

| Component | Path / Source | License | Notes |
| :--- | :--- | :--- | :--- |
| **Three.js r178** | `vendor/three/` ([threejs.org](https://threejs.org)) | MIT (`vendor/three/LICENSE`) | Vendored WebGL2 engine, loaders, controls, Draco decoder |
| **ToyCar.glb** | `references/ToyCar.glb` (Khronos `glTF-Sample-Assets`) | CC0 1.0 Public Domain | Default public showcase asset used in `studio/` & GitHub Pages deploy |
| **RobotExpressive.glb** | `references/RobotExpressive.glb` (Three.js examples / Tomás Laulhé) | CC0 1.0 Public Domain | Secondary public showcase asset included in GitHub Pages deploy |
| **ferrari.glb** | `references/ferrari.glb` (Three.js examples) | Three.js example asset | Local study/inspection only — **excluded** from public GitHub Pages bundle |

## External Runtime Dependencies (Not Bundled)

- **Blender** (`5.2 LTS` recommended) — GPL-2.0-or-later, invoked via CLI subprocess for headless `.py` builds, `inspect`, `breakdown`, and Cycles rendering.
- **FFmpeg / FFprobe** — LGPL/GPL, invoked via CLI subprocess for deterministic H.264/AAC encoding and `verify`.
- **Chromium / Google Chrome** — invoked via CDP for headless deterministic WebGL frame capture.
- **Python 3 + NumPy** — optional helper for procedural audio synthesis (`audio/make_audio.py`).
