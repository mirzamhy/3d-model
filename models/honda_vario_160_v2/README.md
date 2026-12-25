# Honda Vario 160 ABS putih doff, versi 2

Dibangun ulang dari titik ukur foto. Versi 1 (`../honda_vario_160/`) tidak diubah.

- `honda_vario_160_v2.glb`: hasil akhir. 1 unit = 1 m, roda menyentuh lantai di Z = 0.
- `renders/akhir_*.png`: render akhir. `inspeksi/`: hasil `tools/inspect_glb.py`.
- Bagian yang bisa digerakkan: `Steer_Assembly` (setang, garpu, roda depan, spakbor depan), `Wheel_F`, `Wheel_R`.

## Membangun ulang
Jalankan dari folder ini:

    blender --factory-startup -b --python bangun.py -- --ekspor --pandang hero_kiri,kokpit --sampel 40 --res 1500x1000

- `bash uji.sh semua kokpit,speedo A`: render cepat dan bandingkan dengan foto A.
- `python buat_tekstur.py`: gambar ulang speedometer, muka kunci, ikon saklar.
- `ukur/periksa.py`: uji poros roda, putaran setang, tabrakan, simetri, bagian melayang.
- `--tembak "kaki:395,355"`: sebutkan objek di piksel tertentu.

## Isi `parts/`
`panel.py` pembuat panel dari titik foto, `bodi_depan.py`, `bodi_belakang.py`, `lampu_depan.py`, `kokpit.py`, `roda.py`, `sisi_kiri.py`, `stiker.py`, `bahan.py`.
Rangka dan mesin (`frame_and_engine.py`, `powertrain.py`) masih dari versi 1 dengan perbaikan kecil.

## Belum dipastikan
- Sudut kemudi 26,5 derajat dan trail 85 mm adalah anggapan dari versi 1.
- Ukuran dalam speedometer dan kunci dibaca dari foto galeri, bukan diukur dari motor asli.
- Kabel setang kaku, jadi menyentuh dek dalam kalau setang diputar penuh.
