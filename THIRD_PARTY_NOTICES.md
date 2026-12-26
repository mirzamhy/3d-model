# Third-Party Notices

`clay2final` itself is released under the [MIT License](./LICENSE) by **Mirza Muhyidin (mirzamhy)**.
This repository also redistributes or interoperates with the following third-party components and external tools:

| Component | Path / Source | License | Notes |
| :--- | :--- | :--- | :--- |
| **Three.js r178** | `vendor/three/` ([threejs.org](https://threejs.org)) | MIT (`vendor/three/LICENSE`) | Vendored WebGL2 engine, loaders, controls, Draco decoder |
| **ToyCar.glb** | `references/ToyCar.glb` (Khronos `glTF-Sample-Assets`) | CC0 1.0 Public Domain | Default public showcase asset used in `studio/` & GitHub Pages deploy |
| **RobotExpressive.glb** | `references/RobotExpressive.glb` (Three.js examples / Tomás Laulhé) | CC0 1.0 Public Domain | Secondary public showcase asset included in GitHub Pages deploy |
| **ferrari.glb** | `references/ferrari.glb` (Three.js examples) | Three.js example asset | Local study/inspection only — **excluded** from public GitHub Pages bundle |

## UNAIR Kampus C: Map Data, Satellite Imagery, Photos, and Video

`unair-kampus-c/` was modeled from the sources below. The MIT License of this repository covers the builder scripts and the
geometry they produce. It does **not** cover the map data or the university logo, which stay with their owners.

### Files in this repository

| Files (under `unair-kampus-c/references/`) | Source | Terms |
| :--- | :--- | :--- |
| `osm_unair_c_full.json`, `unair_c_metrics.json`, `unair_c_blueprint.png`, `acc/acc_osm_vertices_local_m.json` | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), via Overpass API | ODbL 1.0 (attribution, share-alike for databases) |
| `olah_kampus_c.json` | Building outlines from © OpenStreetMap contributors; tree positions and roof colours measured from Esri World Imagery (no imagery included) | ODbL 1.0 for the OpenStreetMap part |
| `logo_unair.png`, also embedded in the textures of the building `.glb` files | Universitas Airlangga | University mark; used only to depict the real buildings |

### Studied locally, not in this repository

These photos, video frames, and satellite images were used as modeling references. All rights stay with their owners, so the files
are listed in `.gitignore` and are not distributed here.

- [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9), Esri and its imagery suppliers: `sat_unair_c_*.jpg`, `satellite/`. Recreate them with `fetch_unair_c_satellite.py`; only `olah_kampus_c.py` needs them, the masterplan builder does not.
- Google Street View and Google Satellite, © Google: facades, roofs, and the front gate.
- Universitas Airlangga (UNAIRTV): [x4AGuZXXnoY](https://www.youtube.com/watch?v=x4AGuZXXnoY), [BNg7fz4XylU](https://www.youtube.com/watch?v=BNg7fz4XylU), and the *Bloesoekan* series [cblHfS3iz00](https://www.youtube.com/watch?v=cblHfS3iz00) and [7RT59hbf_EY](https://www.youtube.com/watch?v=7RT59hbf_EY) (Masjid Ulul 'Azmi, the basis for the pierced screen pattern).
- Direktorat Sarana Prasarana UNAIR: [news 141](https://sarpras.unair.ac.id/news/141/show), [news 147](https://sarpras.unair.ac.id/news/147/show).
- Other YouTube channels: MUHAMMAD RAZIF ARSYAD ([Zc7G8SoOGIs](https://www.youtube.com/watch?v=Zc7G8SoOGIs)), Nindya Kalyana ([BECoy7Vs0Ys](https://www.youtube.com/watch?v=BECoy7Vs0Ys)), Dani Dolan22 ([OXSVEXPdElw](https://www.youtube.com/watch?v=OXSVEXPdElw)), D4RU ([8P97TsAsG_o](https://www.youtube.com/watch?v=8P97TsAsG_o)), Terbang Lagi ([MGB0BJyUoio](https://www.youtube.com/watch?v=MGB0BJyUoio)), abbad skycity ([MYmZxUChCH4](https://www.youtube.com/watch?v=MYmZxUChCH4)).
- Wikimedia Commons: sulos and antonov0002 (CC BY 3.0), San mignone (CC BY-SA 4.0), YakFadhil (CC0), cicityara (public domain).

## External Runtime Dependencies (Not Bundled)

- **Blender** (`5.2 LTS` recommended) — GPL-2.0-or-later, invoked via CLI subprocess for headless `.py` builds, `inspect`, `breakdown`, and Cycles rendering.
- **FFmpeg / FFprobe** — LGPL/GPL, invoked via CLI subprocess for deterministic H.264/AAC encoding and `verify`.
- **Chromium / Google Chrome** — invoked via CDP for headless deterministic WebGL frame capture.
- **Python 3 + NumPy** — optional helper for procedural audio synthesis (`audio/make_audio.py`).
