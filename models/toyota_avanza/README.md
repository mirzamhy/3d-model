# Toyota Avanza 1.5 G CVT (generasi W100, Indonesia, abu-abu metalik)

Dibangun dari foto putar resmi, foto interior 360 derajat, dan foto jalanan. Alurnya sama dengan seri motor, lihat `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `toyota_avanza.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 934 ribu segitiga, 78 bahan.
- `renders/`: render akhir. `renders/inspect/`: hasil `tools/inspect_glb.py`.

## Bagian yang bisa digerakkan
| Poros | Isi | Catatan |
|---|---|---|
| `Door_FL/FR/RL/RR` | pintu, kaca, panel dalam, saklar | putar pada sumbu tegak, diuji sampai 65 derajat |
| `Mirror_L/R` | spion | ikut pintu depan |
| `Tailgate` | pintu bagasi, kaca, spoiler, wiper, pelat nomor | putar pada sumbu X, diuji sampai 80 derajat |
| `Steering_Wheel` | lingkar setir dan tombolnya | putar pada sumbu Z lokal |
| `Kemudi_FL/FR` | arah belok roda depan, termasuk kaliper | diuji sampai 30 derajat |
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram atau tromol | kaliper tidak ikut berputar |

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 4,411 m | 4,395 m |
| Lebar tanpa spion | 1,733 m | 1,730 m |
| Tinggi | 1,700 m | 1,700 m |
| Jarak sumbu roda | 2,750 m | 2,750 m |

## Membangun ulang
Jalankan dari folder ini, di Git Bash:

    python buat_tekstur.py
    ./coba.sh --simpan C:/folder/avanza.blend --ekspor
    BL=C:/folder/avanza.blend ./b.sh --pandang hero_kiri,kabin_depan --sampel 40 --res 1400x875

- `b.sh`: render dari hasil bangun tersimpan, tanpa membangun ulang. `--buka 'Door_FL:-62,Tailgate:-78'` membuka bagian, `--zebra` memeriksa kemulusan bodi.
- `akhir.sh`: semua render akhir, satu proses per gambar.
- `cek.sh`: uji bagian lepas, poros roda, dan bukaan pintu pada GLB.
- `lihat.sh`: render dari kamera foto lalu disandingkan. Fotonya tidak disimpan di repo. `data/kamera.json` berisi letak kameranya.

## Isi `parts/`
`bodi.py`, `muka.py`, `buntut.py`, `jendela.py` (bodi luar); `lampu.py`, `lampu_b.py`; `roda.py`, `kolong.py`; `dasbor.py`, `setir.py`; `kabin.py` (plafon, pilar, panel pintu, bagasi, sabuk); `jok.py`; `pisah.py` (poros bagian bergerak); `rakit.py` (urutan).

## Belum dipastikan
- Ukuran dihitung dari foto, bukan diukur dari mobil asli. Panjang model lebih 16 mm dari data resmi.
- Kolong, suspensi, isi lampu, dan bagian bawah panel pintu tidak terlihat jelas di foto. Bentuknya perkiraan.
- Ruang mesin tidak dibuat. Kap mesin tidak bisa dibuka.
- Penyangga gas pintu bagasi tidak dibuat.

## Sumber acuan
- https://www.toyota.astra.co.id/product/avanza
- https://commons.wikimedia.org/wiki/Category:Toyota_Avanza_(W100)
- Foto putar dan panorama kabin di situs Auto2000, serta galeri oto.com
