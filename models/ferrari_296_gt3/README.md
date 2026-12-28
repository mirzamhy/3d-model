# Ferrari 296 GT3 (untuk game balapan)

Luar mobil dibuat detail. Kabin hanya diisi yang terlihat lewat kaca. Bentuknya dihitung dari 13 foto Wikimedia Commons (hanya dilihat, tidak disimpan di repo).

| Berkas | Segitiga | Ukuran | Mesh | Dipakai untuk |
|---|---|---|---|---|
| `ferrari_296_gt3.glb` | 337.927 | 8,8 MB | 278 | garasi, menu, foto, video |
| `ferrari_296_gt3_balap.glb` | 100.204 | 4,1 MB | 10 | mobil di lintasan |

1 unit = 1 m, roda menyentuh lantai di Z = 0. Depan mobil menghadap -Z di Three.js.

## Bagian yang bisa digerakkan
| Poros | Isi |
|---|---|
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram; berputar |
| `Brake_FL/FR/RL/RR` | kaliper; ikut belok, tidak ikut berputar |
| `Steering_Wheel` | setir |

Pintu, kap, dan tutup mesin tidak bisa dibuka. Contoh memutar dan membelokkan roda ada di `viewer.html`.

## Ukuran
| | Model | Data acuan |
|---|---|---|
| Jarak sumbu roda | 2,660 m | 2,660 m |
| Lebar bodi | sekitar 2,02 m (2,282 m dengan spion) | 2,050 m |
| Jejak roda depan / belakang | 1,726 / 1,710 m | 1,726 / 1,710 m |
| Diameter ban depan / belakang | 0,68 / 0,71 m | 30/68-18 dan 31/71-18 |
| Panjang | 4,726 m dari bibir depan sampai sayap | angka versi GT3 tidak ditemukan (versi jalan raya 4,565 m) |
| Tinggi | 1,151 m sampai tiang sayap, 1,293 m dengan antena | angka versi GT3 tidak ditemukan (versi jalan raya 1,187 m) |

## Uji di Three.js
Layar 1280x760, satu lampu berbayang: 12 mobil versi balap sekitar 14 ms per gambar. Belum termasuk lintasan, penonton, dan efek.

Buka lewat server lokal dari akar repo: `viewer.html`. Tambahkan `?n=12` untuk 12 mobil.

## Membangun ulang
Dari folder ini, di Git Bash:

    python buat_tekstur.py
    ./bikin.sh --ekspor                                          # versi detail, 1-2 menit
    F2_H=.055 KERJA=$TEMP/f296_renggang.blend ./bikin.sh          # kulit bodi berjala renggang
    blender --factory-startup -b --python ringan.py -- <f296_renggang.blend> ferrari_296_gt3_balap.glb
    ./z.sh "hero_kiri,belakang_kanan" lihat.jpg                   # render cepat

Corak ada di `parts/corak.py`. Alamat folder sementara di skrip `.sh`, `gabung.py`, dan `l.py` perlu diganti di komputer lain.

## Belum dipastikan
- Ukuran detail dihitung dari foto, bukan diukur dari mobil asli. Foto acuannya campuran 296 GT3 dan versi Evo; sirip dan aero mengikuti versi pertama.
- Kolong, suspensi, dan isi kabin disederhanakan. Kolong tidak dinilai lewat render.
- Pelek memakai tujuh pasang jari-jari. Tiap tim memakai pelek berbeda.
- Sudut bawah lampu depan masih sedikit berkerut kalau dilihat sangat dekat.
- Corak merah-hitam, nomor 29, dan perisai kuning "296" buatan sendiri. Nama dan bentuk mobil Ferrari tetap milik Ferrari; perlu izin atau diganti kalau gamenya dirilis.

## Sumber acuan
- https://www.ultimatecarpage.com/spec/8813/Ferrari-296-GT3-Evo.html
- https://www.conceptcarz.com/s32414/ferrari-296-gt3.aspx
- https://commons.wikimedia.org (foto Ferrari 296 GT3)
