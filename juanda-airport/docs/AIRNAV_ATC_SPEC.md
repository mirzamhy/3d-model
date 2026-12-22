# AirNav Indonesia Surabaya & ATC Tower Juanda (63 m) — 3D & Operational Specification

> **Phase 1C Deep-Dive** — Calibrated directly from **`File:ATC Juanda.jpg`** ([03_Tower.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/photos/03_Tower.jpg)), **`File:Juanda1.jpg`** ([04_Tower.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/photos/04_Tower.jpg)), **`PK-LEI @ SUB`** ([15_PK_LEI_SUB.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/photos_v2/15_PK_LEI_SUB.jpg)), and **Esri `z=19` (~0.30 m/px) satellite orthophotos** ([sat_z19_airnav_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/sat_z19_airnav_sheet.jpg)).

---

## 1. Visual Blueprint & Reference Files

* **Architectural Elevation & Plan CAD Diagram:** [atc_tower_juanda_blueprint.png](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/atc_tower_juanda_blueprint.png)
* **Sub-Meter `z=19` Satellite Zooms (~0.30 m/px):**
  * [sat_z19_atc_tower_aob.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/sat_z19_atc_tower_aob.jpg) — Main 63 m ATC Tower + T-wing terracotta AOB building + apron parking stands
  * [sat_z19_gedung_radar.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/sat_z19_gedung_radar.jpg) — `Gedung Radar` east of T1 (**lattice steel radar tower**, NOT a geodesic dome!)
  * [sat_z19_south_navy_tower.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/sat_z19_south_navy_tower.jpg) — South/Navy apron interface
* **External Reference Photos (`VCR` / Indonesian ATC / `SMR` radar display):** [airnav_ref_photos_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/airnav_ref_photos_sheet.jpg) · [credits.json](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/photos/credits.json)

---

## 2. Hero Structure 1: Juanda Main ATC Control Tower (`63 m`, `atc_tower_juanda.glb`)

* **Operator:** Perum LPPNPI (**AirNav Indonesia**) Kantor Cabang Surabaya (Gedung AOB / Tower, Bandara Internasional Juanda, Kode Pos `61253`).
* **Exact Runway-Aligned Position:** `(X = 42.0 m, Y = 649.6 m)` (`-7.374128, 112.788091`) — right at the **west edge of Terminal 1 / North Apron**, giving unobstructed 360° sightlines across **RWY 10/28**, **T1 North Apron**, **Cargo Apron**, and **T2 South Apron**.

### Exact Z-Level & Geometry Spec (for Blender 5.2 `bpy`)

| Elevation `Z` (m) | Architectural Tier | Exact Shape / Dimensions | Material & Details |
| :---: | :--- | :--- | :--- |
| **`0.0 – 9.0 m`** | **AOB Base & Twin Terracotta Wings** | Central concrete podium (`~24 × 18 m`) + **2 symmetric East/West rectangular wings** (`sat_z19_atc_tower_aob.jpg`, hipped roofs to `~11.0 m`) | Off-white/cream concrete `#DCD6C8`, terracotta tiled hipped roofs `#98563A`, dark horizontal ribbon windows, **yellow louvered vents** (`03_Tower.jpg`), **AirNav Indonesia** blue sign (`#135EA4`) |
| **`9.0 – 46.0 m`** | **Slender Octagonal Shaft** | 8-sided prism (`~6.0 m` across flats, slightly vertical/minimal taper), **10 horizontal panel seams** (~`3.5 m` spacing) | Precast cream concrete `#ECE6D8`; **4-slot dark vertical fluted louver grooves** running up cardinal faces (`03_Tower.jpg`); **~11 stacked dark rectangular stairwell slits** on side face (`04_Tower.jpg`) |
| **`46.0 – 51.4 m`** | **Tier 1: Flared Corbel + Mechanical Floor** | Octagonal outward bevel fanning `~6.0 → 9.2 m` across flats, topped with recessed dark shadow/louver band (`4.2 m` tall) | Precast cream concrete + dark anodized louvers `#20242A` |
| **`51.4 – 54.6 m`** | **Tier 2: Sub-Cab Equipment / Rest Floor** | Octagonal outward bevel to `~10.6 m` across flats | Cream concrete fascia + continuous dark ribbon window band |
| **`54.6 – 56.0 m`** | **Tier 3: Catwalk Parapet + Service Cages** | Octagonal parapet `~11.6 m` across flats (`~12.4 m` outer deck) | Cream concrete parapet + **twin protruding red-framed exterior maintenance cages** (`#BC382E`, visible clearly in `03_Tower.jpg`!) |
| **`56.0 – 60.0 m`** | **Tier 4: VCR 360° Slanted Glass Cab** | 8-sided **15° outward anti-glare glass slant** (base `~9.8 m` → top `~11.4 m`), **2 panes per face = 16 tinted panes** | Dark green-blue tinted glass (`Roughness 0.04`, subtle specular sky reflection), dark steel vertical mullions, interior circular ATCO console |
| **`60.0 – 63.0 m`** | **Overhanging Beveled Roof Fascia & Deck** | Flared white/cream roof (`~12.6 m` across flats) + perimeter steel safety guardrail | Cream concrete/ACP fascia + white safety rail |
| **`63.0 – 70.5 m`** | **Antenna & Beacon Crown** | **Central tall VHF/lightning mast (~70.5 m tip)** + 8 peripheral whip antennas + microwave dish | Red aviation obstruction lights (`63.5 m` & `70.5 m` pulsing!) + **rotating alternating Green / White Aerodrome Beacon** (ICAO standard civil airport!) |

### VCR Interior (Visible During Dusk / Night / Close-Up Shots!)
* **Layout:** Central lift/stairwell octagonal core (`~2.8 m`), encircled by **ergonomic curved ATCO consoles** (`Tower 118.3`, `Ground 118.9`, `Clearance/Assistant` facing **South** toward Runway 10/28; `Supervisor / SMR` facing North).
* **Interior Night Glow:**
  * Low-glare **red night-vision gooseneck lamps** (`#FF2A1A`) illuminating flight progress strips without ruining dark adaptation.
  * Crisp glowing **green/black Surface Movement Radar (SMR) display texture** (inspired by `05_SMR_Radar.jpg`: green runway/taxiway map with moving aircraft target blips!) + **AirNav Radar airspace screen** (`01_AirNav_Radar.jpg`) + cyan/blue flight data strips (`#18B8FF`).

---

## 3. Surrounding AirNav & Regulatory Complex (OSM Verified)

From `sat_z19_atc_tower_aob.jpg` and `juanda_detailed_metrics.json`:
* **`Otoritas Bandar Udara Wilayah III`** (`129.2, 666.4 m` | `52.6 × 61.3 m`, **6 levels**) — large multi-story office block immediately east of the ATC Tower.
* **`Grha Satu`** (`-48.5, 652.6 m` | `29.1 × 46.7 m`, **2 levels**) — administration building immediately west of the ATC Tower.
* **`Gedung Radar` (East of T1)** (`1,389.6, 849.4 m` | `33.9 × 28.2 m`) — verified on **`sat_z19_gedung_radar.jpg` (~0.30 m/px)**:
  * **Flat grey rectangular concrete operations building** (NOT a white geodesic dome!).
  * **Tall red-and-white painted steel lattice radar/communications tower** standing beside the building inside a fenced grassy compound bordered by tropical trees, plus small white technical shelters/AC units.
  * Houses terminal surveillance / secondary radar (`ASR / MSSR`) hardware supporting Surabaya Approach & Terminal operations.
* **Secondary South / Navy Tower** (observed in `15_PK_LEI_SUB.jpg` right behind the Lion Air A330 wing):
  * Shorter blue-grey steel/concrete control tower with **catwalk deck** and a **spinning rectangular SMR radar scanner bar mounted directly on the roof**!
  * Awesome dynamic animated prop for the background skyline of our takeoff scene (rotating smoothly at ~1 Hz!).

---

## 4. AirNav Indonesia Brand Identity & Signage

* **Official Corporate Colors:**
  * **Primary Blue:** **`#135EA4`**
  * **White:** **`#FFFFFF`**
  * **Neutral Grey:** **`#7C7D7D`**
* **Signage Placement:** Lit corporate fascia sign **`AirNav Indonesia — Cabang Surabaya`** on the airside AOB base wall beneath the tower shaft.

---

## 5. Authentic WARR Radio Frequencies & Takeoff Audio Cues

For our takeoff video soundtrack, we can blend authentic **WARR** procedural radio-effect callouts (subtle VHF bandpass `300–3000 Hz` + mild squelch click!) matching the exact real frequencies:

| Unit | Frequency | Authentic Example Phrase (Takeoff Sequence) |
| :--- | :---: | :--- |
| **Juanda ATIS** | **`128.2 MHz`** | *"Juanda Information Alpha, Runway 28 in use, wind 270 at 8 knots, visibility 10 km..."* |
| **Juanda Ground** | **`118.9 MHz`** *(alt `119.15`)* | *"Taxi to holding point Runway 28 via NP1, N5N, N7..."* |
| **Surabaya Tower** | **`118.3 MHz`** *(sec `118.1`)* | *"Line up and wait Runway 28"* → ***"Cleared for takeoff Runway 28, wind 270 at 8"*** |
| **Surabaya Approach** | **`125.1 MHz`** | *"Airborne passing 1,000 feet, contact Surabaya Approach 125.1"* |
