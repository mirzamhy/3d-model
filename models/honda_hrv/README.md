# Honda HR-V RS e:HEV (facelift 2025, Indonesia, Blazing Red Pearl atap hitam)

Dibangun dari foto jalanan, foto pameran, dan foto interior resmi (hanya dilihat, tidak disimpan di repo). Alurnya sama dengan Avanza, Pajero Sport, dan Brio, lihat `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `honda_hrv.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 1,32 juta segitiga, 86 bahan.
- `renders/`: render akhir. `renders/inspect/`: hasil `tools/inspect_glb.py`.

## Bagian yang bisa digerakkan
| Poros | Isi | Catatan |
|---|---|---|
| `Door_FL/FR/RL/RR` | pintu, kaca, panel dalam, saklar, lis ambang | putar pada sumbu tegak, diuji sampai 65 derajat |
| `Mirror_L/R` | spion | ikut pintu depan |
| `Tailgate` | pintu bagasi, kaca, spoiler, wiper, lampu tengah | putar pada sumbu X, diuji sampai 80 derajat |
| `Steering_Wheel` | lingkar setir, tombol, tuas perlambatan | putar pada sumbu Z lokal, diuji sampai 200 derajat |
| `Kemudi_FL/FR` | arah belok roda depan, termasuk kaliper | diuji sampai 20 derajat |
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram | kaliper tidak ikut berputar |

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 4,393 m | 4,385 m |
| Lebar bodi | 1,789 m | 1,790 m |
| Tinggi dengan antena | 1,582 m | 1,590 m |
| Jarak sumbu roda | 2,610 m | 2,610 m |

Tinggi atap tanpa antena 1,560 m. Dengan spion lebarnya 2,028 m.

## Membangun ulang
Jalankan dari folder ini, di Git Bash. Bangun dibagi tiga bagian yang jalan bersamaan, lalu digabung.

    python buat_tekstur.py
    ./penuh.sh            # 1 bodi dan kaca, 2 gril-lampu-roda-kolong, 3 kabin; sekitar 1 menit
    ./satu.sh --ekspor    # gabung, jepit kabin ke dalam bodi, pisah poros, tulis GLB
    ./b.sh --pandang hero_kiri --sampel 40 --res 1400x875

- `penuh.sh 3; satu.sh`: cukup bangun kabin kalau yang diubah hanya kabin.
- `b.sh`: render dari hasil gabungan. `--buka 'Door_FL:-62,Tailgate:-78'` membuka bagian, `--cocok 'F2;K1'` merender dari kamera foto.
- `akhir.sh`: semua render akhir. `cek.sh`: uji bagian lepas, poros roda, dan bukaan pintu pada GLB.
- `data/kamera_akhir.json` berisi letak kamera tiap foto. Fotonya sendiri tidak ada di repo.
- Hasil antara disimpan di folder sementara. Ganti alamat foldernya di skrip sebelum dipakai di komputer lain.

## Belum dipastikan
- Ukuran detail dihitung dari foto, bukan diukur dari mobil asli.
- Atap kaca panoramik diperkirakan dari foto interior. Belum ada foto atas yang cukup jelas.
- Panel dalam pintu belakang diperkirakan. Bahasa bentuknya mengikuti pintu depan, yang diukur dari foto.
- Kolong, suspensi, dan bagian dalam bagasi tidak terlihat jelas di foto. Bentuknya perkiraan.
- Pintu belakang yang dibuka sekitar 30 derajat masih menyentuh ambang di beberapa titik kecil.
- Saat roda depan belok penuh, ban sedikit menyentuh piring pegas di balik roda.
- Ruang mesin hanya diisi benda sederhana. Kap mesin tidak bisa dibuka.

## Sumber acuan
- https://www.honda-indonesia.com/hr-v
- https://www.honda-indonesia.com/hr-v/features
- https://www.oto.com/mobil-baru/honda/hr-v
- https://oto.detik.com/mobil/d-7958509/spesifikasi-honda-hr-v-hybrid-mesin-fitur-dan-harga
- https://paultan.org/bm/panduan-kereta/honda/hr-v/rv/rs-e:hev-2024/
- https://commons.wikimedia.org (foto HR-V RS e:HEV facelift dan interior HR-V/Vezel, CC BY-SA 4.0)
