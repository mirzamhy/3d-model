# Honda Brio RS CVT (facelift 2023, Indonesia, Phoenix Orange Pearl atap hitam)

Dibangun dari foto jalanan, foto interior resmi, dan penampil warna di situs Honda (hanya dilihat, geometrinya tidak disalin). Alurnya sama dengan Avanza dan Pajero Sport, lihat `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `honda_brio.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 1,17 juta segitiga, 84 bahan.
- `renders/`: render akhir. `renders/inspect/`: hasil `tools/inspect_glb.py`.

## Bagian yang bisa digerakkan
| Poros | Isi | Catatan |
|---|---|---|
| `Door_FL/FR/RL/RR` | pintu, kaca, panel dalam, saklar | putar pada sumbu tegak, diuji sampai 65 derajat |
| `Mirror_L/R` | spion | ikut pintu depan |
| `Tailgate` | pintu bagasi, kaca, spoiler, wiper | putar pada sumbu X, diuji sampai 80 derajat |
| `Steering_Wheel` | lingkar setir dan tombolnya | putar pada sumbu Z lokal, diuji sampai 200 derajat |
| `Kemudi_FL/FR` | arah belok roda depan, termasuk kaliper | diuji sampai 25 derajat |
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram atau tromol | kaliper tidak ikut berputar |

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 3,810 m | 3,810 m |
| Lebar bodi | 1,683 m | 1,680 m |
| Tinggi atap, tanpa antena | 1,486 m | 1,485 m |
| Jarak sumbu roda | 2,405 m | 2,405 m |

Dengan gagang pintu lebarnya 1,695 m, dengan spion 1,984 m.

## Membangun ulang
Jalankan dari folder ini, di Git Bash. Bangun dibagi tiga bagian yang jalan bersamaan, lalu digabung.

    python buat_tekstur.py
    ./penuh.sh            # 1 bodi dan kaca, 2 gril-lampu-roda-kolong, 3 kabin; sekitar 1 menit
    ./satu.sh --ekspor    # gabung, jepit kabin ke dalam bodi, pisah poros, tulis GLB
    ./b.sh --pandang hero_kiri --sampel 40 --res 1400x875

- `penuh.sh 3; satu.sh`: cukup bangun kabin kalau yang diubah hanya kabin.
- `b.sh`: render dari hasil gabungan. `--buka 'Door_FL:-62,Tailgate:-78'` membuka bagian, `--zebra` memeriksa kemulusan bodi.
- `akhir.sh`: semua render akhir. `cek.sh`: uji bagian lepas, poros roda, dan bukaan pintu pada GLB.
- `ukur/apa.py`: menyebut nama bagian di piksel tertentu pada sebuah render. `ukur/tembus.py`: mencari bagian kabin yang keluar dari bodi.
- `lihat.sh`, `dampingan.sh`, `sb.sh`: render dari kamera foto lalu disandingkan. Fotonya tidak disimpan di repo. `data/kamera.json` berisi letak kameranya.
- Hasil antara disimpan di folder sementara. Ganti alamat foldernya di skrip sebelum dipakai di komputer lain.

## Belum dipastikan
- Ukuran detail dihitung dari foto, bukan diukur dari mobil asli.
- Pilar C belakang masih sedikit bergelombang kalau dilihat dengan pantulan zebra.
- Kolong, suspensi, bagian dalam bagasi, dan isi lampu tidak terlihat jelas di foto. Bentuknya perkiraan.
- Pada bukaan sekitar 30 derajat, trim atas pintu bagasi masih menyentuh bingkai di dekat engsel. Terbuka penuh dan tertutup tidak bermasalah.
- Ruang mesin tidak dibuat. Kap mesin tidak bisa dibuka.

## Sumber acuan
- https://www.honda-indonesia.com/brio
- https://www.honda-indonesia.com/assets/3d/brio-color/index.html
- https://oto.detik.com/mobil/d-6709356/new-honda-brio-2023-spesifikasi-harga-dan-pilihan-warna
- https://moladin.com/mobil-baru/honda/honda-brio/spesifikasi
- https://www.oto.com/en/mobil-baru/honda/brio/gambar
- https://commons.wikimedia.org (foto Honda Brio RS 2023 dan 2025, luar dan interior)
