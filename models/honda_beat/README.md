# Honda BeAT (generasi 2024, warna biru doff)

Dibangun dari titik ukur foto resmi AHM, dengan alur yang sama seperti Vario 160 v3 dan Scoopy. Catatan alurnya ada di `obsidian/24-Alur-Kerja-Kendaraan-Detail.md`.

- `honda_beat.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0. Sekitar 894 ribu segitiga.
- `renders/akhir_*.png`: render akhir. `inspeksi/`: hasil `tools/inspect_glb.py`.
- Bagian yang bisa digerakkan: `Steer_Assembly` (setang, garpu, roda depan, spakbor depan), `Wheel_F`, `Wheel_R`.

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 1,871 m | 1,876 m |
| Lebar tanpa spion | 0,669 m | 0,669 m |
| Tinggi tanpa spion | 1,081 m | 1,080 m |
| Jarak sumbu roda | 1,255 m | 1,255 m |

## Membangun ulang
Jalankan dari folder ini:

    blender --factory-startup -b --python bangun.py -- --ekspor --pandang hero_kiri,kokpit --sampel 40 --res 1600x1125

- `bash coba.sh --bagian semua --cocok S1,D1 --awalan t_`: render cepat dari kamera foto, untuk ditumpuk dengan fotonya.
- `bash cek.sh`: uji bagian melayang, poros roda, putaran setang, dan simetri sekaligus.
- `python buat_tekstur.py`: gambar ulang speedometer, LCD, stiker, lencana, dan ikon.
- `ukur/tabrak.py`: letak tabrakan dua objek. `@20` di antara pasangan memutar setang 20 derajat.
- `ukur/titik.py`, `ukur/hitung.py`, `ukur/tambah.py`, `ukur/kiri.py`: titik ukur dan hitungan kamera foto.

## Isi `parts/`
`bodi_depan.py`, `bodi_belakang.py`, `dek.py`, `lampu.py`, `kokpit.py`, `pernik.py` (konsol kunci, kait, logo), `roda.py`, `mesin.py`, `ekor.py`. `ruang.py` mendorong dinding dalam sampai garpu dan spakbor bebas berputar. `dudukan.py` membuat pasak tersembunyi supaya tidak ada bagian yang melayang.

## Belum dipastikan
- Ukuran dihitung dari foto, bukan diukur dari motor asli.
- Bagian dalam mesin, isi lampu, dan braket tersembunyi adalah perkiraan bentuk.
- Batas putar setang tidak tercantum di data resmi. Uji putar memakai 38 derajat ke kiri dan kanan.
- Poros kemudi menembus dinding dalam roda depan, seperti poros di dalam lubang.
