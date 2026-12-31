# 1990 BMW M3 Sport Evolution (E30 / Evo III — Brilliant Red 308)

Dibangun dari 13 foto eksterior terkalibrasi (1 unit standar pabrik yang sama, Brilliant Red 308, interior kulit Nappa hitam + sabuk pengaman merah + velg 16" Style 5 Nogaro Silver), 15 foto detail/pintu terbuka, dan 15 foto kabin (hanya dipakai mengukur di luar repo, tidak disimpan di repo). Mengikuti alur 7 tahap di `obsidian/27-Panduan-Kendaraan-untuk-Gemini.md` dan `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `bmw_m3_e30_sport_evo.glb`: berkas akhir (`4,44 MB`, 1 unit = 1 m, roda menapak lantai di `Z = 0,000 m`, `178.128` segitiga, `70` mesh + `9` poros gerak, `44` bahan PBR).
- `renders/`: render akhir studio & bukaan (`final_*.png`, `final_buka_*.png`).
- `inspeksi/`: hasil verifikasi wajib `tools/inspect_glb.py --all-passes` (`spec.json`, PBR, zebra, clay, wireframe).

## Bagian yang bisa digerakkan

| Poros | Isi | Catatan |
| :--- | :--- | :--- |
| `Engsel_Pintu_L` / `Engsel_Pintu_R` | `Pintu_*`, `Kaca_Pintu_*`, `Bingkai_dan_Gagang_Pintu_*`, `DoorCard_*`, `Spion_*` | Putar pada sumbu Z, diuji hingga `-58°` (kiri) & `+54°` (kanan) |
| `Engsel_Bagasi` | `Bagasi`, `Detail_Bagasi`, `Lapisan_Dalam_Bagasi`, `Sayap_Sport_Evo` | Putar pada sumbu X, diuji hingga `-52°` |
| `Setir_FL` / `Setir_FR` | `Kaliper_Roda_FL/FR`, `Roda_FL/FR` | Poros belok roda depan |
| `Roda_FL` / `Roda_FR` / `Roda_RL` / `Roda_RR` | `Ban_Roda_*`, `Velg_Roda_*`, `Rotor_Roda_*` | Kaliper rem tetap diam saat roda berputar |

## Ukuran GLB final dibanding data resmi

| Ukuran | GLB Final | Data Resmi | Selisih |
| :--- | :---: | :---: | :---: |
| Panjang total (splitter ke flap sayap) | `4,344 m` | `4,345 m` | `-1,0 mm` |
| Lebar bodi tanpa spion (kulit bodi) | `1,679 m` | `1,680 m` | `-1,3 mm` |
| Lebar total dengan spion | `1,872 m` | — | — |
| Tinggi atap tanpa antena | `1,378 m` | `1,360–1,370 m` | `+8 mm` (mengikuti siluet foto) |
| Tinggi total dengan antena depan | `1,574 m` | — | — |
| Jarak sumbu roda (`WB`) | `2,565 m` | `2,565 m` | `0,0 mm` |
| Jejak roda belakang | `1,444 m` | `1,445 m` | `-1,0 mm` |
| Jejak roda depan | `1,404 m` | `1,424 m` | `-20 mm` (fitment ban 225/45 R16 di dalam lip box-flare) |
| `Z_min` (kontak ban ke lantai) | `-0,0004 m` | `0,000 m` | `-0,4 mm` |

## Membangun ulang

Jalankan dari folder `models/bmw_m3_e30_sport_evo`:

```powershell
python parts\textures.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python bangun.py -- --ekspor --pandang hero_kiri,belakang34,muka_dekat,lampu_b_dekat --sampel 28 --res 1400x875 --awalan final_
```

Untuk merender pintu & bagasi terbuka:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python bangun.py -- --buka 'Engsel_Pintu_L:-58,Engsel_Pintu_R:54,Engsel_Bagasi:-52' --pandang hero_kiri,kabin_buka,dasbor_dekat,bagasi_buka --sampel 28 --res 1400x875 --awalan final_buka_
```

Untuk pemeriksaan GLB wajib (dari akar repo `3d-studio-lab`):

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\inspect_glb.py -- models\bmw_m3_e30_sport_evo\bmw_m3_e30_sport_evo.glb models\bmw_m3_e30_sport_evo\inspeksi --all-passes
```

## Catatan kejujuran & batasan
- **Kalibrasi kamera (`data/kamera_akhir.json`):** 13 foto eksterior, 44 landmark, 457 observasi → median residual `3,52 px` pada lebar `2.560 px`.
- **Bagian yang diperkirakan (tidak terlihat langsung di kamera terkalibrasi eksterior):** geometri dalam kolong (muffler, gardan, half-shaft, rel jok), kedalaman ruang bagasi, dan profil penampang kabin/dasbor/jok (dirakit mengikuti proporsi visual 15 foto kabin `K1`–`K15` di dalam batas kulit bodi terukur, bukan BA terpisah).
- **Kap mesin:** tidak berengsel (ruang mesin S14B25 tidak dimodelkan; pintu kiri, pintu kanan, dan bagasi berengsel penuh).
- **Foto acuan:** seluruh foto acuan berada di luar repo (`C:\Mirza Personal\foto-acuan\`) dan tidak disertakan di git.
