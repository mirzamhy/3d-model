# Yamaha NMAX Turbo (Indonesia, biru-abu doff)

Dibangun dari foto putar resmi Yamaha (36 sudut) dan foto varian Turbo Indonesia. Alurnya sama dengan Vario 160 v3, Scoopy, dan BeAT, lihat `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `yamaha_nmax_turbo.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 869 ribu segitiga.
- `renders/akhir_*.png`: render akhir. `inspeksi/`: hasil `tools/inspect_glb.py`.
- Bagian yang bisa digerakkan: `Steer_Assembly` (setang, garpu, roda depan, spakbor depan), `Wheel_F`, `Wheel_R`.

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 1,933 m | 1,935 m |
| Lebar sampai ujung tuas | 0,741 m | 0,740 m |
| Tinggi tanpa spion | 1,201 m | 1,200 m |
| Jarak sumbu roda | 1,340 m | 1,340 m |
| Tinggi jok pengendara | 0,766 m | 0,770 m |

## Membangun ulang
Jalankan dari folder ini:

    blender --factory-startup -b --python bangun.py -- --bagian semua --ekspor --pandang hero_kiri,kokpit --sampel 40 --res 1600x1125

- `bash coba.sh --cocok U25,A29 --awalan t_`: render cepat dari kamera foto, untuk disandingkan dengan fotonya. Daftar jendela ada di `parts/jendela.py`.
- `bash cek.sh`: uji bagian melayang, poros roda, putaran setang, dan simetri sekaligus.
- `python buat_tekstur.py`: gambar ulang layar, ikon saklar, dan lencana.
- `ukur/tabrak.py`: letak tabrakan dua objek.
- `ukur/lacak.py`, `ukur/garis_foto.py`, `ukur/hitung_garis.py`: garis bodi dari foto dan hitungan kedalamannya. `ukur/nm_kamera.json`: letak 36 kamera foto.

## Isi `parts/`
`bodi_depan.py`, `bodi_belakang.py`, `dek.py`, `kokpit.py`, `lampu.py`, `roda.py`, `mesin.py`, `ekor.py`, `pernik.py` (lencana dan baut). `tambal.py` menjahit bidang di antara garis bodi. `ruang.py` membuat ruang putar roda depan. `dudukan.py` membuat pasak tersembunyi dan kisi angin ruang roda.

## Belum dipastikan
- Ukuran dihitung dari foto, bukan diukur dari motor asli.
- Letak lencana YECVT di tutup saringan udara adalah perkiraan. Foto putarnya memakai versi Eropa yang tidak punya lencana itu.
- Bagian dalam mesin, isi lampu, rangka, dan braket tersembunyi adalah perkiraan bentuk.
- Batas putar setang tidak tercantum di data resmi. Uji putar memakai 38 derajat ke kiri dan kanan.
- Poros kemudi dan kabel menembus tutup dek, seperti lewat lubang.
