# BMW M4 GT3 EVO (untuk game balapan)

Luar mobil dibuat detail. Kabin hanya diisi yang terlihat lewat kaca. Bentuknya dihitung dari foto Wikimedia Commons (hanya dilihat, tidak disimpan di repo).

| Berkas | Segitiga | Ukuran | Mesh | Dipakai untuk |
|---|---|---|---|---|
| `bmw_m4_gt3.glb` | 342.831 | 8,8 MB | 274 | garasi, menu, foto, video |
| `bmw_m4_gt3_balap.glb` | 97.881 | 3,8 MB | 10 | mobil di lintasan |

1 unit = 1 m, roda menyentuh lantai di Z = 0. Depan mobil menghadap -Z di Three.js.

## Bagian yang bisa digerakkan
| Poros | Isi |
|---|---|
| `Wheel_FL/FR/RL/RR` | ban, pelek, cakram; berputar |
| `Brake_FL/FR/RL/RR` | kaliper; ikut belok, tidak ikut berputar |
| `Steering_Wheel` | setir |

Pintu dan kap tidak bisa dibuka. Contoh memutar dan membelokkan roda ada di `viewer.html`.

## Ukuran
| | Model | Data resmi |
|---|---|---|
| Panjang | 5,021 m | 5,020 m |
| Lebar bodi | sekitar 2,03 m (2,132 m dengan spion) | 2,040 m |
| Tinggi | 1,381 m sampai sayap, 1,425 m dengan antena | 1,308 m (bisa disetel) |
| Jarak sumbu roda | 2,917 m | 2,917 m |

## Uji di Three.js
Layar 1280x720, satu lampu berbayang: 12 mobil versi balap sekitar 15 ms per gambar. Belum termasuk lintasan, penonton, dan efek.

Buka lewat server lokal dari akar repo: `viewer.html`. Tambahkan `?n=12` untuk 12 mobil.

## Membangun ulang
Dari folder ini, di Git Bash:

    python buat_tekstur.py
    ./bikin.sh --ekspor                                        # versi detail, sekitar 1 menit
    M4_H=.055 KERJA=$TEMP/m4_renggang.blend ./bikin.sh          # kulit bodi berjala renggang
    blender --factory-startup -b --python ringan.py -- <m4_renggang.blend> bmw_m4_gt3_balap.glb
    ./z.sh "hero_kiri,belakang_kanan" lihat.jpg                 # render cepat

Corak ada di `parts/corak.py`. Alamat folder sementara di skrip `.sh` dan `l.py` perlu diganti di komputer lain.

## Belum dipastikan
- Ukuran detail dihitung dari foto, bukan diukur dari mobil asli.
- Kolong, suspensi, dan isi kabin disederhanakan. Kolong tidak dinilai lewat render.
- Tali derek depan lebih tebal daripada di foto.
- Corak dan nomor 07 buatan sendiri. Nama dan logo BMW tetap merek dagang; perlu izin atau diganti kalau gamenya dirilis.

## Sumber acuan
- https://www.bmw-m.com/en/fastlane/motorsport/race-cars/bmw-m4-gt3-evo.html
- https://www.bmw-m.com/en/fastlane/motorsport/race-cars/bmw-m4-gt3.html
- https://commons.wikimedia.org (foto BMW M4 GT3 dan M4 GT3 Evo)
