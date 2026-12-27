# Mitsubishi Pajero Sport Dakar Ultimate 4x4 AT (model tahun 2026, Indonesia, putih mutiara)

Dibangun dari foto putar resmi, panorama kabin resmi, dan foto jalanan. Alurnya sama dengan Avanza dan seri motor, lihat `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `mitsubishi_pajero_sport.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 1,38 juta segitiga, 87 bahan.
- `renders/`: render akhir. `renders/inspect/`: hasil `tools/inspect_glb.py`.

## Bagian yang bisa digerakkan
| Poros | Isi | Catatan |
|---|---|---|
| `Door_FL/FR/RL/RR` | pintu, kaca, panel dalam, saklar | putar pada sumbu tegak, diuji sampai 65 derajat |
| `Mirror_L/R` | spion | ikut pintu depan |
| `Tailgate` | pintu bagasi, kaca, spoiler, wiper, pelat nomor | putar pada sumbu X, diuji sampai 80 derajat |
| `Steering_Wheel` | lingkar setir dan tombolnya | putar pada sumbu Z lokal, diuji sampai 200 derajat |
| `Kemudi_FL/FR` | arah belok roda depan, termasuk kaliper | diuji sampai 25 derajat |
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram | kaliper tidak ikut berputar |

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 4,848 m | 4,825 m |
| Lebar tanpa spion | 1,815 m | 1,815 m |
| Tinggi | 1,832 m | 1,835 m |
| Jarak sumbu roda | 2,800 m | 2,800 m |

## Membangun ulang
Jalankan dari folder ini, di Git Bash. Bangun penuh memakan 2–3 menit.

    python buat_tekstur.py
    T=420 ./coba.sh --simpan C:/folder/pajero.blend --ekspor
    BL=C:/folder/pajero.blend ./b.sh --pandang hero_kiri,kabin_depan --sampel 40 --res 1400x875

- `b.sh`: render dari hasil bangun tersimpan, tanpa membangun ulang. `--buka 'Door_FL:-62,Tailgate:-78'` membuka bagian, `--zebra` memeriksa kemulusan bodi.
- `penuh.sh`, `kb.sh`: bangun mobil penuh atau kabin saja, lalu simpan ke folder sementara. Ganti alamat foldernya sebelum dipakai di komputer lain.
- `akhir.sh`: semua render akhir, satu proses per gambar.
- `cek.sh`: uji bagian lepas, poros roda, dan bukaan pintu pada GLB.
- `lihat.sh`, `dampingan.sh`: render dari kamera foto lalu disandingkan. Fotonya tidak disimpan di repo. `data/kamera.json` berisi letak kameranya.

## Belum dipastikan
- Ukuran dihitung dari foto, bukan diukur dari mobil asli. Panjang model lebih 23 mm dari data resmi dan sebabnya belum ketemu.
- Kolong, suspensi, isi lampu, serta ukuran jok baris ketiga tidak terlihat jelas di foto. Bentuknya perkiraan.
- Sudut atas bumper belakang masih sedikit bergelombang kalau dilihat dengan pantulan zebra.
- Ruang mesin tidak dibuat. Kap mesin tidak bisa dibuka.
- Penyangga gas pintu bagasi tidak dibuat.

## Sumber acuan
- https://www.mitsubishi-motors.co.id/our-cars/new-pajero-sport
- https://www.oto.com/mobil-baru/mitsubishi/pajero-sport/gambar
- https://moladin.com/mobil-baru/mitsubishi/mitsubishi-pajero-sport/spesifikasi
- https://www.carexpert.com.au/mitsubishi/pajero-sport/2025-gls-josm5a8820250801
