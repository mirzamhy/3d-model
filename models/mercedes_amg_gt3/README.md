# Mercedes-AMG GT3 Evo (untuk game balapan)

Luar mobil dibuat detail. Kabin hanya diisi yang terlihat lewat kaca. Bentuknya dihitung dari foto Wikimedia Commons (hanya dilihat, tidak disimpan di repo).

| Berkas | Segitiga | Ukuran | Mesh | Dipakai untuk |
|---|---|---|---|---|
| `mercedes_amg_gt3.glb` | 365.698 | 9,1 MB | 291 | garasi, menu, foto, video |
| `mercedes_amg_gt3_balap.glb` | 115.402 | 4,5 MB | 10 | mobil di lintasan |

1 unit = 1 m, roda menyentuh lantai di Z = 0. Depan mobil menghadap -Z di Three.js.

## Bagian yang bisa digerakkan
| Poros | Isi |
|---|---|
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram; berputar |
| `Brake_FL/FR/RL/RR` | kaliper; ikut belok, tidak ikut berputar |
| `Steering_Wheel` | setir |

Pintu dan kap tidak bisa dibuka. Contoh memutar dan membelokkan roda ada di `viewer.html`.

## Ukuran
| | Model | Data yang diterbitkan |
|---|---|---|
| Panjang | 4,745 m | 4,746 m |
| Lebar bodi | 2,048 m (2,132 m dengan spion) | 2,049 m |
| Tinggi atap | 1,240 m (1,301 m sampai sayap, 1,356 m dengan antena) | 1,238 m |
| Jarak sumbu roda | 2,630 m | tidak ditemukan untuk GT3; 2,630 m adalah angka AMG GT jalan raya |

## Uji di Three.js
Jendela 1024x768 dengan skala layar 1,5: 12 mobil versi balap sekitar 20-40 ms per gambar. BMW M4 GT3 di layar yang sama memberi rentang yang sama. Belum termasuk lintasan, penonton, dan efek.

Buka lewat server lokal dari akar repo: `viewer.html`. Tambahkan `?n=12` untuk 12 mobil.

## Membangun ulang
Dari folder ini, di Git Bash:

    python buat_tekstur.py
    ./bikin.sh --ekspor                                          # versi detail, sekitar 1 menit
    AMG_H=.055 KERJA=$TEMP/amg_renggang.blend ./bikin.sh          # kulit bodi berjala renggang
    blender --factory-startup -b --python ringan.py -- <amg_renggang.blend> mercedes_amg_gt3_balap.glb
    ./z.sh "hero_kiri,belakang_kanan" lihat.jpg                   # render cepat

Corak ada di `parts/corak.py`. Alamat folder sementara di skrip `.sh` dan `l.py` perlu diganti di komputer lain.

## Belum dipastikan
- Ukuran detail dihitung dari foto, bukan diukur dari mobil asli.
- Kolong, suspensi, dan isi kabin disederhanakan. Kolong tidak dinilai lewat render.
- Corak dan nomor 21 buatan sendiri. Nama dan logo Mercedes-AMG tetap merek dagang; perlu izin atau diganti kalau gamenya dirilis.

## Sumber acuan
- https://hauptracingteam.de/en/mercedes-amg-gt3.html
- https://www.conceptcarz.com/s29876/mercedes-benz-amg-gt3-evo.aspx
- https://en.wikipedia.org/wiki/Mercedes-AMG_GT
- https://commons.wikimedia.org (foto Mercedes-AMG GT3 Evo)
