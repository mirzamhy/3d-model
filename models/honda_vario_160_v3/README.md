# Honda Vario 160 ABS putih doff, versi 3

Dibangun ulang dari titik ukur foto. Versi 1 (`../honda_vario_160/`) dan versi 2 (`../honda_vario_160_v2/`) tidak diubah.

Yang baru di versi 3: dek dalam dibentuk ulang dengan kedalaman yang diukur dari foto, serta detail roda, rem, mesin, radiator, CVT, sokbreker, dan knalpot. Speedometer dibentuk ulang dari foto komponen asli 37100-K2S-N11 (tipe ABS) dan foto pabrik unit putih.

- `honda_vario_160_v3.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0.
- `renders/akhir_*.png`: render akhir. `renders/inspeksi_v3/`: hasil `tools/inspect_glb.py`.
- Bagian yang bisa digerakkan: `Steer_Assembly` (setang, garpu, roda depan, spakbor depan), `Wheel_F`, `Wheel_R`.

## Membangun ulang
Jalankan dari folder ini:

    blender --factory-startup -b --python bangun.py -- --ekspor --pandang hero_kiri,kokpit --sampel 40 --res 1500x1000

- `bash uji.sh semua kokpit,speedo A`: render cepat dan bandingkan dengan foto A.
- `python buat_tekstur.py`: gambar ulang speedometer, muka kunci, ikon saklar, dan motif grip.
- `ukur/periksa.py`: uji poros roda, putaran setang, tabrakan, simetri, bagian melayang.
- `ukur/melayang.py`: cari komponen yang tidak menempel. `ukur/celah_lepas.py`: ukur jaraknya. `ukur/sinar.py`: urutan objek dari belakang ke depan di satu titik.
- `ukur/kedalaman_dek.py`: hitung kamera foto belakang-kanan dan kedalaman titik dek dalam. `ukur/banding_foto.py`: sandingkan foto itu dengan render `dek_foto`.
- `ukur/ukur_saklar.py`: titik ukur grip dan saklar dari foto pabrik. `ukur/tembus.py`: bukti bagian grip dan saklar saling menyambung, plus lebar setang. `ukur/garis_saklar.py`: garis luar rumah, tombol, sayap, dan kabel gas dalam milimeter. `ukur/kamera_ahm.py`: uji kamera foto pabrik dengan titik bodi.
- `ukur/kedalaman_meter.py`: hitung bentuk 3D speedometer dari tiga foto (selisih tengah sekitar 3 piksel atau 0,5 mm).
- `--tembak "kaki:395,355"`: sebutkan objek di piksel tertentu.

## Isi `parts/`
`meter.py` speedometer: cover, mika dua lapis, tombol SELECT/SET, tiang emblem, lengan hitam setang. `saklar.py` grip dan rumah saklar kiri-kanan (35200/35130-K2S-N11), `pola_grip.py` pola alur grip. `dek_dalam.py` tulang tengah, ceruk gantungan, bak kanan, laci kiri, modul kunci. `roda_detail.py`, `mesin_detail.py`, `bodi_detail.py` detail mekanis dan pengikat.
`panel.py` pembuat panel dari titik foto, `bodi_depan.py`, `bodi_belakang.py`, `lampu_depan.py`, `kokpit.py`, `roda.py`, `sisi_kiri.py`, `stiker.py`, `bahan.py`.
Rangka dan mesin (`frame_and_engine.py`, `powertrain.py`) masih dari versi 1 dengan perbaikan kecil.

## Isi layar speedometer
GLB memakai `textures/meter.png` dan `meter_nyala.png`: semua ruas dan lampu menyala seperti saat kontak baru diputar. Untuk tampilan motor diam (0 km/h, jam 10:08, TOTAL 160 km) ganti dengan `meter_jalan.png` dan `meter_jalan_nyala.png`.

## Belum dipastikan
- Kedalaman dek dalam dihitung dari satu foto (selisih umumnya 1 sampai 17 mm). Bagian bawah boks kiri-kanan paling lemah datanya.
- Isi laci kiri (colokan USB) tidak dimodelkan, tutupnya tertutup.
- Bagian dalam mesin adalah perkiraan bentuk.
- Panjang 1,886 m, data resmi 1,929 m.
- Sudut kemudi 26,5 derajat dan trail 85 mm adalah anggapan dari versi 1.
- Ukuran speedometer dihitung dari foto, bukan diukur dari motor asli. Skalanya bergantung pada lebar layar 106,4 mm hasil hitungan itu. Ukuran kunci dibaca dari foto galeri.
- Grip, rumah saklar, dudukan spion, kabel gas, dan lipatan sayap hitam diukur dari satu foto pabrik, dicocokkan dengan foto komponen. Kedalaman sisi yang tidak terlihat di foto itu masih perkiraan. Di foto, rumah saklar tampak sekitar 7 mm lebih ke luar; model digeser 4 mm supaya lebar setang tetap 679 mm (data resmi).
- Panjang grip 108,5 mm dan diameter 31,5 mm menyesuaikan lebar resmi itu, bukan hasil ukur langsung.
- Panel putih di bawah setang tampak lebih rendah dan lebih sempit daripada di foto pabrik. Foto itu tampaknya memakai lensa panjang dari jauh, dan titik bodi berasal dari empat foto lain, jadi posisinya tidak digeser. Lebar sudut atas panel masih perlu foto lain untuk dipastikan.
- Kabel setang kaku, jadi menyentuh dek dalam kalau setang diputar penuh.
