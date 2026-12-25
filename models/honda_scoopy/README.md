# Honda Scoopy Stylish Brown

Dibangun dari titik ukur foto resmi AHM, dengan alur yang sama seperti Vario 160 v3. Catatan alurnya ada di `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `honda_scoopy.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 742 ribu segitiga.
- `renders/akhir_*.png`: render akhir. `inspeksi/`: hasil `tools/inspect_glb.py`.
- Bagian yang bisa digerakkan: `Steer_Assembly` (setang, garpu, roda depan, spakbor depan), `Wheel_F`, `Wheel_R`.

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 1,861 m | 1,869 m |
| Lebar | 0,690 m | 0,693 m |
| Tinggi tanpa spion | 1,074 m | 1,075 m |
| Jarak sumbu roda | 1,251 m | 1,251 m |

## Membangun ulang
Jalankan dari folder ini:

    blender --factory-startup -b --python bangun.py -- --ekspor --pandang hero_kiri,kokpit --sampel 40 --res 1280x900

- `bash coba.sh --bagian semua --cocok S3,A1 --awalan t_`: render cepat dari kamera foto, untuk ditumpuk dengan fotonya.
- `python buat_tekstur.py`: gambar ulang speedometer, stiker, lencana, dan ikon.
- `ukur/periksa.py`: poros roda, putaran setang, tabrakan, simetri.
- `ukur/melayang.py`: kelompok komponen yang tidak tersambung ke badan motor. Argumen `Nama:0.05` menggeser satu objek sebagai kontrol.
- `ukur/tabrak.py`: letak tabrakan dua objek. `ukur/tembus.py`: sambungan grip dan saklar.
- `ukur/titik.py`, `ukur/hitung.py`, `ukur/kamera_r.py`: titik ukur dan hitungan kamera foto.

## Isi `parts/`
`bodi_depan.py`, `bodi_belakang.py`, `dek.py`, `lampu.py`, `kokpit.py`, `roda.py`, `mesin.py`, `ekor.py`. `dudukan.py` membuat braket dan pasak tersembunyi supaya tidak ada bagian yang melayang. `permukaan.py` dan `panel.py` membuat kulit bodi dan memotong panelnya.

## Belum dipastikan
- Ukuran dihitung dari foto, bukan diukur dari motor asli.
- Bagian dalam mesin, braket tersembunyi, dan gantungan mesin adalah perkiraan bentuk.
- Lantai pijakan di sisi jauh tampak lebih rendah daripada di foto samping.
- Leher setang menembus tutup atas seperti poros di dalam lubang. Kabel setang kaku, jadi ikut menembus tutup kalau setang diputar.
