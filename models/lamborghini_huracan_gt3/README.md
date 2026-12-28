# Lamborghini Huracán GT3 EVO2 (untuk game balapan)

Luar mobil dibuat detail. Kabin hanya diisi yang terlihat lewat kaca. Bentuknya dihitung dari foto Wikimedia Commons (hanya dilihat, tidak disimpan di repo).

| Berkas | Segitiga | Ukuran | Mesh | Dipakai untuk |
|---|---|---|---|---|
| `lamborghini_huracan_gt3.glb` | 338.294 | 8,8 MB | 296 | garasi, menu, foto, video |
| `lamborghini_huracan_gt3_balap.glb` | 104.295 | 4,4 MB | 10 | mobil di lintasan |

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
| Panjang | 4,708 m dari bibir depan sampai sayap; bodi saja sekitar 4,50 m | 4,551 m |
| Lebar | 2,217 m dengan spion; bodi sekitar 2,04 m | 2,221 m |
| Tinggi | 1,172 m; 1,390 m dengan antena | 1,165 m |
| Jarak sumbu roda | 2,648 m | 2,648 m |
| Diameter ban depan / belakang | 0,680 / 0,705 m | 325/680-18 dan 325/705-18 |

Selisih panjang belum terjawab: sumbernya tidak menyebut titik ukurnya. Bentuk mengikuti foto, tidak dipaksa ke angka itu.

## Uji di Three.js
Layar 1280x760, satu lampu berbayang: 12 mobil versi balap sekitar 12-15 ms per gambar. Belum termasuk lintasan, penonton, dan efek.

Buka lewat server lokal dari akar repo: `viewer.html`. Tambahkan `?n=12` untuk 12 mobil.

## Membangun ulang
Dari folder ini, di Git Bash:

    python buat_tekstur.py
    ./bikin.sh --ekspor                    # versi detail, 1-2 menit
    ./race.sh                              # versi balap
    ./z.sh "hero_kanan,belakang_kanan" lihat.jpg      # render cepat

Corak ada di `parts/corak.py`. Alamat folder sementara di skrip `.sh` dan `l.py` perlu diganti di komputer lain.
Pemeriksa: `ukur/cek_tembus.py` (bagian yang menembus kulit) dan `ukur/cek_glb.py <berkas.glb>` (sama, tetapi dibaca dari GLB akhir).

## Belum dipastikan
- Ukuran detail dihitung dari foto, bukan diukur dari mobil asli.
- Garis atap masih berselisih sekitar 2 cm terhadap dua foto; foto lain cocok.
- Kolong, suspensi, dan isi kabin disederhanakan.
- Ada tonjolan halus kecil pada pantulan di belakang mulut udara samping.
- Corak hijau-hitam, nomor 63, dan lambang perisai buatan sendiri. Nama dan bentuk mobil tetap milik Lamborghini; perlu izin atau diganti kalau gamenya dirilis.

## Sumber acuan
- https://www.h-r.com/en/2024/11/28/abt-lamborghini-huracan-gt3-evo2-with-hr-racing-springs/
- https://www.fortloc.com/pages/articles/topcars/LamborghiniHuracanGT3EVO2/
- https://lemansultimate.com/cars/lamborghini-huracan-lmgt3-evo2/
- https://www.conceptcarz.com/s32256/lamborghini-huracan-gt3-evo2.aspx
- https://commons.wikimedia.org (foto Lamborghini Huracán GT3 EVO2)
