# Master Research & Blueprint Specification (v2): Bandara Internasional Juanda (`WARR / SUB`) & Aircraft Takeoff

> **Phase 1B Complete** — Verified from **1,311 OpenStreetMap GIS elements** (`1,000` building polygons + all `22` named taxiways), **63 Esri World Imagery satellite tiles** (`z=15` overview + `4×` `z=17` zone close-ups at ~1.2 m/pixel), **28 Wikimedia Commons photos** (`12` v1 + `16` v2 exterior/apron/dusk/signage), **ICAO Annex 14** runway marking standards, and **2 CC BY 4.0 aircraft `.glb` inspections** in Blender 5.2.

---

## 1. Real-World GIS Layout & Complete Named Landmarks (OSM Verified)

* **Airport:** Bandara Internasional Juanda (Sedati, Sidoarjo / Surabaya, Jawa Timur)
* **Codes:** ICAO **`WARR`** / IATA **`SUB`**
* **ARP:** `07°22′47″S 112°47′13″E` | Elevation: **`9 ft / 3 m AMSL`**
* **Source Files:** [osm_juanda_full.json](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/osm_juanda_full.json) · [juanda_detailed_metrics.json](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/juanda_detailed_metrics.json) · [juanda_detailed_blueprint.png](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/juanda_detailed_blueprint.png) · [sat_juanda_overview.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/sat_juanda_overview.jpg) · [sat_juanda_zones.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/sat_juanda_zones.jpg)

### Runway-Aligned Local-Meter Coordinate Frame
Origin `(0, 0)` = Runway 10/28 midpoint (`-7.379827, 112.786769`), rotated `+9.26°` so Runway 10/28 lies horizontally along **`X`** (`-1,500 m` RWY 10 West → `+1,500 m` RWY 28 East, North = **`+Y`**):

| Landmark / Zone | Center `(X, Y)` m | Footprint `(W × D)` m | Levels / Height | Notes (Satellite & Photo Verified) |
| :--- | :---: | :---: | :---: | :--- |
| **Runway 10/28** | `(0.0, -0.2)` | `3,000 × 45` (`3,161.6` total) | `0 m` | Asphalt, PCN `83 F/D/X/T`, heading `99.26°/279.26°`, `100 m` stopways w/ yellow chevrons |
| **Terminal 1 (Domestik)** | `(843.5, 694.1)` | `800.3 × 129.5` | ~18–26 m | Giant central terracotta **Joglo pyramid roof** + flanking hipped roofs + white airside concourse + **~11 garbarata** |
| **North Apron (T1)** | `(703.6, 521.9)` | `1,411.7 × 154.2` | `0 m` | Concrete/asphalt apron with high-mast floodlights & stand lead-in loops |
| **Juanda Tower Control (ATC)** | `(42.0, 649.6)` | Point (`-7.374128, 112.788091`) | **`63 m` (~15 fl.)** | AirNav Surabaya: fluted cream concrete polygonal shaft + flared 360° dark-glass cab + antenna crown |
| **Otoritas Bandar Udara Wil. III** | `(129.2, 666.4)` | `52.6 × 61.3` | **6 levels** | Immediately east of ATC Tower |
| **Grha Satu** | `(-48.5, 652.6)` | `29.1 × 46.7` | **2 levels** | Immediately west of ATC Tower |
| **Masjid At-Taqwa** | `(398.6, 794.5)` | `49.9 × 51.4` | ~16 m | Terracotta-brown arched arcade mosque with Joglo roof (NW of T1) |
| **Grha Amukti Praja** | `(1,387.8, 666.7)` | `52.7 × 97.6` | ~10–14 m | East end of T1 complex |
| **Gedung Radar** | `(1,389.6, 849.4)` | `33.9 × 28.2` | ~18–25 m | East-side secondary tower/ASR radar station (`1403.4, 851.3`) |
| **Kantor Proyek Perluasan T1** | `(1,167.3, 968.3)` | `32.6 × 12.9` | 1–2 levels | Landside north-east of T1 |
| **Cargo Apron** | `(-437.1, 360.7)` | `340.1 × 122.4` | `0 m` | NW side between T1 & RWY 10 |
| **Gedung Empu Domestik** | `(-467.0, 556.1)` | `126.9 × 21.4` | ~10 m | White/pale metal-roof cargo warehouse |
| **Gedung Maintenance** | `(-462.5, 655.4)` | `95.4 × 18.6` | ~10 m | Maintenance warehouse behind cargo |
| **BMKG Stasiun Meteorologi** | `(-622.5, 708.2)` | `23.3 × 34.3` | 1–2 levels | Weather station + obs hut `(-609.1, 499.9)` |
| **Gedung Pengamanan** | `(-214.4, 640.8)` | `21.5 × 44.0` | 1–2 levels | Security building |
| **Satgaspam TNI AL** | `(764.1, 830.5)` | `10.8 × 20.3` | 1 level | North perimeter naval guard post |
| **Terminal 2 Complex (Int'l)** | `(-1,062.9, -565.4)` | ~`550 × 90` (est. sat) | ~18–22 m | **3 large parallel ribbed pale-silver curved steel-truss hall bays** + eastern extension bays (~6–8 garbarata) |
| **South Apron (T2)** | `(-875.3, -463.8)` | `844.1 × 197.6` | `0 m` | Wide-body & narrow-body stands (supports B747/A330/B777 + A320/B738) |
| **Navy Apron (West & East)** | `(-254.4, -514.8)` / `(460.6, -574.8)` | `417 × 124` / `473 × 159` | `0 m` | TNI-AL / Puspenerbal airbase (`33` helipads nearby) |
| **Merpati Maintenance Center** | `(-2,082.9, -367.7)` | `129.0 × 89.8` | ~18 m | Iconic large maintenance hangar far west |
| **West / East Alarm Areas** | `(-1,403.8, -262.3)` / `(1,445.9, -245.1)` | `286 × 62` / `264 × 49` | `0 m` | Emergency pads near both thresholds |

### All 22 Verified OSM Taxiway Designators
* **North Side (connecting RWY 10/28 ↔ Parallel Taxiways ↔ T1 North Apron / Cargo):**
  `N1`, `N2`, `N3N`, `N3S`, `N4`, `N5N`, `N5S`, `N6`, `N7`, `N8`, `N9`, `N10`, **`NP1`, `NP2`** (apron/parallel lanes)
* **South Side (connecting RWY 10/28 ↔ T2 South Apron / Navy Apron):**
  `S1`, `S2`, `S3`, `S4` *(TNI-AL Navy connection)*, `S5`, `S6`, **`SP1`, `SP2`**
* **Gates:** T1 (~`14–15` gates, `~11` garbarata) | T2 (~`9` gates, `~8` garbarata).

---

## 2. Satellite- & Photo-Verified Architectural DNA

Cross-referenced from [juanda_exterior_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/juanda_exterior_sheet.png) (`16` exterior/apron/dusk/signage photos), [juanda_photos_sheet.png](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/juanda_photos_sheet.png) (`12` v1 photos), and `z=17` satellite zooms [sat_juanda_zones.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/sat_juanda_zones.jpg):

### A. Terminal 1 (`01_Apron_wide.jpg`, `02_Airport_ext.jpg`, `04_DropOff.jpg`, `16_Dawn_0457.jpg`, `Zone A`)
* **Hero Silhouette:** Massive central **terracotta clay-tiled Javanese Joglo pyramid roof** (steep upper crown flaring into shallower lower eaves) flanked symmetrically by smaller **terracotta Limasan/hipped roof pavilions** running across the `800 m` length — unmistakable Juanda identity!
* **Airside Facade:** Long white/warm-cream modernist horizontal concrete concourse strip (`~11` white/glass **garbarata jet bridges** visible in `Zone A`), continuous dark-tinted horizontal ribbon windows, bold red/dark raised fascia sign: **`"BANDAR UDARA INTERNASIONAL JUANDA"`** spanning right across the airside roofline (`02_Airport_ext.jpg`).
* **Landside Drop-Off Canopy (`04_DropOff.jpg`):** Sweeping curved **wood/amber-toned louvered steel rib canopy** supported by dramatic sculpted concrete portal piers, accented by charcoal-and-yellow **`Gerbang Keberangkatan / Departure Gates`** overhead gantries.
* **Interior / Glazed Hints (visible through night glass):** Bold black-and-white chevron acoustic ceiling baffles (`03_T1_facade.jpg`) and warm wood/amber terminal glow (`16_Dawn_0457.jpg`).
* **Color Palette:** Terracotta roof `#9B563A` / `#7C412B`, warm cream concrete `#DDD8CD`, dark bronze/tinted glass `#1E262B`, red fascia lettering `#A82424`, warm amber canopy louvers `#C98A42`.

### B. Terminal 2 (`Zone B`, `02_T2_ext.png`)
* **Hero Silhouette:** Modern eco-airport architecture — **3 prominent parallel pale-silver ribbed curved/vaulted steel-truss hall roofs** on the western side connected to a horizontal glazed airside pier with **`~6–8` garbarata bridges** (capable of wide-body A330/B747/B777 stands).
* **Facade:** Expansive full-height glazed curtain wall supported by V-columns and sweeping curved overhangs, warm wood-toned interior columns visible through clear glazing (`02_T2_ext.png`).
* **Color Palette:** Pale anodized aluminum/silver roof `#C8D0D4` with dark seam ribs `#5B656B`, blue-grey reflective curtain glass `#3A5463`, exposed white/silver steel trusses `#DCE2E6`, warm teak columns `#A4693D`.

### C. Iconic 63-Meter ATC Tower & AirNav Indonesia Surabaya (`03_Tower.jpg`, `04_Tower.jpg`, `15_PK_LEI_SUB.jpg`, `Zone C`)
> **Full dedicated architectural blueprint & operational spec:** [AIRNAV_ATC_SPEC.md](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/docs/AIRNAV_ATC_SPEC.md) · [atc_tower_juanda_blueprint.png](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/atc_tower_juanda_blueprint.png) · [sat_z19_airnav_sheet.jpg](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/airnav_atc/sat_z19_airnav_sheet.jpg)
* **Exact Location:** West edge of Terminal 1 / North Apron at `(42.0, 649.6)` (`63 m` / ~15 stories, AirNav Indonesia Surabaya Branch).
* **Observed Geometry:**
  * Slender **off-white/cream concrete fluted octagonal shaft** with crisp vertical corner ribs, **4-slot vertical louver grooves**, horizontal panel joints, and ~11 stacked dark rectangular stairwell window slits.
  * **Multi-tiered flared overhanging observation cab**: stepped bevel corbel rings, dark recessed perimeter walkway/shadow ring, **twin red-framed exterior maintenance cages**, **15° outward-slanted 360° dark tinted panoramic glass (16 panes)** framed by crisp mullions.
  * Sloped white cab roof crowned with **VHF antennas, central spire (~70.5 m tip), red obstruction beacons, and green/white rotating aerodrome beacon**.
  * Symmetric **T-wing terracotta hipped-roof AOB base building** (`sat_z19_atc_tower_aob.jpg`) + yellow utility vents + AirNav Blue `#135EA4` signage.
  * **`Gedung Radar`** (`sat_z19_gedung_radar.jpg` verified): flat grey rectangular building + **red-and-white steel lattice radar tower** (NOT a white geodesic dome!), plus **secondary South/Navy control tower** with spinning rooftop SMR bar (`15_PK_LEI_SUB.jpg`).

### D. Secondary Recognizable Juanda Landmarks
* **Masjid At-Taqwa (`08_Masjid.jpg`, `Zone A`):** `50 × 51 m` mosque NW of T1 — warm terracotta-brown **pointed-arch exterior arcade**, cream illuminated pillars, dark Javanese Joglo pyramidal roof.
* **Landmark Entrance Sign (`05_Sign_name.jpg`):** Monument ground sign **`Angkasa Pura | JUANDA AIRPORT`** (bold red `JUANDA` + white `AIRPORT`) framed by tall royal palms & manicured tropical hedges.
* **Retention Pond (`Zone D`):** Large crisp rectangular dark-green stormwater retention pond immediately north-east of the **Runway 28 threshold** — super distinctive aerial landmark during climb-out!
* **Surroundings (`sat_juanda_overview.jpg`):** Flat coastal East Java landscape — geometric **tambak (fishponds)** to the east/north-east, industrial warehouses & dense red-tiled Sidoarjo/Surabaya neighborhoods to the west/south, Waru–Juanda tollway & looped T1 parking plaza (`Zone A`), lush green grass infields with concrete drainage canals between taxiways.

---

## 3. ICAO Annex 14 Precision Runway 10/28 Markings & Lighting Spec

Verified against `Zone D` satellite imagery (`z=17`) and **ICAO Annex 14 Vol. I** (`3,000 × 45 m` Code 4E precision runway):

| Element | Exact Dimension / Position | Notes |
| :--- | :--- | :--- |
| **Stopway / Blast Pad Chevrons** | `~100 m` outside each threshold | Clearly visible yellow V-chevrons on `Zone D`! |
| **Threshold "Piano Keys"** | **12 white stripes** (6 each side), `30 m` L × `1.8 m` W, `1.8 m` gap | Starts `6 m` past threshold (`Zone D` exact match!) |
| **Runway Designator Numbers** | **`10`** (west) & **`28`** (east) | `~9 m` tall painted white numerals ~`48 m` past threshold |
| **Centerline Dashes** | `30 m` stripe / `20 m` gap, `0.9 m` wide | Continuous along full `3,000 m` axis |
| **Side Edge Stripes** | `0.9 m` solid white | Along both edges (`y = ±21.6 m`) |
| **Touchdown Zone (TDZ) Bars** | **6 pairs** @ `150 m` intervals (`22.5 × 3 m` rectangles) | Omitted within `50 m` of aiming point |
| **Aiming Point Markings** | **`400 m`** from each threshold, `45–60 m` L × `6–10 m` W | Inner edges spaced `18–22.5 m` apart |
| **Rubber Skid Marks** | Heavily darkened asphalt band `300–750 m` past thresholds | Visible clearly in `Zone D` & `sat_juanda_overview.jpg`! |
| **PAPI (4-Light Box)** | Left side of runway, ~`400 m` past threshold | 4 sharp-transition units (`2 white / 2 red` = on 3° glideslope) |
| **HIRL Edge Lights** | Every `60 m` along `y = ±23.5 m` | White (amber last `600 m` caution zone, red runway end, green threshold) |
| **ALS Approach Lights** | Extending `~900 m` east/west beyond thresholds | Bright sequenced strobes ("rabbit lights") for night/dusk! |
| **Taxiway Visuals** | Yellow centerlines, hold-short bars (`double solid + double dashed`), **blue edge lights**, **yellow-on-black illuminated taxiway sign boxes** (`N1–N10`, `S1–S6`, `10–28`) | Add massive plane-spotting realism! |

---

## 4. Apron Life, GSE & Fleet Liveries

* **High-Mast Apron Floodlights (`02_Airport_ext.jpg`, `16_Dawn_0457.jpg`):** Tall steel lattice/tapered poles (`~25–30 m`) with clustered cool-white/amber sodium floodlight heads casting dramatic glare streaks at dawn/dusk/night!
* **Ground Support Equipment (GSE) (`05_Night.jpg`, `06_Garuda_B738.jpg`):** Glass/steel **garbarata jet bridges**, low-profile white pushback tug, passenger boarding stairs, baggage tractor + carts, catering box truck, yellow/white fuel hydrant truck, traffic cones, windsocks (orange-white striped).
* **Hero Airlines Operating at Juanda:**
  * **Garuda Indonesia (`B737-800` — `06_Garuda_B738.jpg`):** White fuselage, dark-blue serif title, deep blue + turquoise/teal ribbon tail & winglets w/ white Garuda emblem.
  * **Lion Air (`B737-800` / `A330` — `07_Lion_B738.jpg`, `15_PK_LEI_SUB.jpg`):** Bold red title, vivid red cowlings, red/white lion tail & winglets.
  * **Citilink (`A320` — `14_Citilink_SUB.jpg`):** Iconic lime-green & dark-green diagonal tail motif + white body.
  * **Pelita Air (`A320` — `05_Night.jpg`):** Dynamic red/blue/green ribbon sweep on tail.
* **Background Parked Fleet (CC BY 4.0 GLBs):** Reuse [B737_nologo.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/aircraft/B737_nologo.glb) (`2,670` tris) & [A320_nologo.glb](file:///C:/Mirza%20Personal/3d-studio-lab/juanda-airport/references/aircraft/A320_nologo.glb) (`5,229` tris) retextured with Garuda/Lion/Citilink liveries for ultra-fast apron density!

---

## 5. Hero Takeoff Aircraft & Takeoff Physics

| Metric | Boeing 737-800 | Airbus A320 (neo / sharklet) |
| :--- | :---: | :---: |
| **Length × Wingspan × Tail H** | `39.47 × 35.79 × 12.55 m` | `37.57 × 35.80 × 11.76 m` |
| **Gear Geometry** | Dual NLG + 2× dual MLG (`13.06 m` wheelbase, `5.71 m` track) | Dual NLG + 2× dual MLG |
| **Takeoff Flaps** | Flaps `5` (or `1` / `15`) | `CONF 1+F` (slats `18°`, flaps `10°`) |
| **$V_r$ Rotation Speed** | `~135–155 kt` (`~70–80 m/s`) | `~130–150 kt` |
| **Rotation & Climb** | `3°/s` → `10–11°` liftoff (`11–12°` tail-strike margin) → `15°` climb | `3°/s` → `10°` liftoff → `12–18°` SRS climb |

* **Articulated Hero Blender 5.2 Nodes (`aircraft_hero.glb`):** Separate `Gear_Nose`, `Gear_Left`, `Gear_Right`, `Wheel_*`, `GearDoors_*`, `Fan_L`, `Fan_R` (spinning turbofan blades!), `Flaps_*`, `Ailerons`/`Elevators`/`Rudder`, emissive `Nav_Red/Green`, `Strobe_Wing/Tail`, `Beacon_Top/Bottom`, `Landing_Lights`, `Cabin_Windows` (glowing at dusk/night!), and packed `2048×2048` PBR Indonesian livery.
* **Rotation Pivot Rule:** Pitch-up (`0° → 10.5°`) pivots around the **main landing gear (MLG) contact axis** while wheels remain planted on asphalt during $V_r$ rotation, then gear retracts cleanly after positive climb!

---

## 6. Modular Build Roadmap (Once User Confirms Choices)

1. **Phase 2A — Blender 5.2 Airport Architecture (`juanda-airport/models/`):**
   * `terminal1_juanda.glb` (Joglo pyramid roof + flanking Limasan roofs + red fascia sign `"BANDAR UDARA INTERNASIONAL JUANDA"` + glazed airside + drop-off wood-louver canopy + ~11 garbarata).
   * `terminal2_juanda.glb` (3 curved ribbed silver steel-truss hall roofs + curtain wall + V-columns + garbarata).
   * `atc_tower_juanda.glb` (`63 m` fluted octagonal concrete shaft + overhanging 360° glass cab + AOB base + antenna/beacons + `Gedung Radar` white geodesic dome).
   * `masjid_attakwa.glb` + `gse_pack.glb` (floodlight masts, pushback tug, stairs, baggage carts, fuel truck, `JUANDA AIRPORT` monument sign).
2. **Phase 2B — Blender 5.2 Hero Articulated Aircraft (`aircraft_hero.glb` + `_clay.glb`):**
   * Smooth SUBSURF fuselage/cockpit/wings/pylons/nacelles + articulated gear/doors/fans/flaps/lights + `2048×2048` Indonesian livery.
3. **Phase 3 — Three.js WebGL2 + FFmpeg Cinema / Reel (`juanda-airport/video/`):**
   * Exact OSM-aligned **Runway 10/28** (`3,000 × 45 m` with ICAO markings, yellow blast chevrons, rubber skid streaks, PAPI, HIRL, ALS, taxiways `N1–N10 / S1–S6`, glowing signage boxes, retention pond, tambak/coastal palms, parked CC BY 4.0 fleet).
   * Realistic takeoff roll → $V_r$ rotation → liftoff past **63 m ATC Tower** & **T1/T2 skyline** + synced jet-engine spool-up / roar / soundtrack audio!

---

## 7. Ready to Build — 4 Choices Needed

1. **Fokus Terminal:** **Terminal 1 (Joglo ikonik)**, **Terminal 2 (atap gelombang modern)**, atau **Full Panoramic (T1 + T2 + ATC 63m + Masjid At-Taqwa + Cargo + Retention Pond)**?
2. **Pesawat & Maskapai:** **Garuda Indonesia (B737-800)**, **Lion Air (B737-800)**, atau **Citilink / Pelita Air (A320)**?
3. **Suasana / Waktu:** **Golden Hour / Dawn Surabaya** (kayak foto `04:57` & `18:28`), **Malam / Hujan Basah** (aspal reflektif ala video Skyline), atau **Siang Cerah Tropis**?
4. **Format Video:** **9:16 IG Reel (Pastel Clay → Realistic Beat Drop)** atau **16:9 Cinematic Plane Spotting Takeoff**?
