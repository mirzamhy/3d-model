# Beruang grizzly v2: jantan besar

Versi kedua (27 Desember 2026): lebih besar, lebih berat, dan lebih garang daripada versi pertama.
Tetap sesuai pilihan awal: empat kaki, tanpa zirah, mata terpejam. Versi pertama tidak diubah.

| Berkas | Isi |
|---|---|
| `beruang_v2.glb` | 734.588 segitiga, 3 draw call, 29 tulang, 68,0 MB. Klip `Diam` (4 d), `Jalan` (1,5 d), `Mengaum` (3,6 d), `Berdiri` (6,4 d) |
| `beruang_v2_ringan.glb` | 93.234 segitiga, 3 draw call, 29 tulang, 9,2 MB, tekstur 1024. Klip bernama sama, **dengan bobot kulit dan langkah yang sudah dibetulkan** |
| `viewer.html` | Penampil Three.js. `python -m http.server 8093` di akar repo, buka `/models/beruang_v2/viewer.html`, tambah `?ringan` untuk versi ringan |
| `renders/` | Gambar Cycles |

Pose dasar tanpa klip: mulut terbuka 27 derajat. Tulang `Rahang` menutupnya. Klip `Jalan` di tempat: majukan **0,67 m per detik** untuk versi penuh, **0,96 m per detik** untuk versi ringan (klipnya 1,35 d).

`Berdiri`: merunduk, bangkit ke dua kaki, mengaum sambil mengayun cakar, lalu jatuh ke empat kaki. Awal dan akhirnya sama dengan pose `Diam`
di detik 0. Puncaknya 2,66 m, tegak penuh dari detik 2,2 sampai 4,7. Selama itu telapak belakang tidak bergeser dan titik berat isi badan
jatuh sekitar 11 cm di belakang ujung jari (`cek_jalan.py` mengukurnya). Tingginya hasil dari pose badan ini, bukan dari data beruang berdiri.
Bulu diikat per ruas ke kulit di bawahnya (`ikat_bulu.py`) supaya perut yang meregang tidak menelan bulu, dan perut diberi lapisan bulu tambahan (`corak.perut`). Bulu perut tetap tampak lebih panjang
dan tipis saat tegak.

## Versi ringan dan perbaikan gerak

`beruang_v2.glb` belum diekspor ulang, jadi masih memakai bobot dan langkah lama. Kode di folder ini sudah versi baru: menjalankan `./semua.sh` tanpa `ringan` akan menimpanya.

- **Bobot kulit** (`anatomi()` di `parts/susun.py`): perut dan rusuk ikut tulang badan, tidak lagi ikut tulang kaki. Regangan 99,9% rusuk mesh saat `Berdiri` turun dari 11,2 menjadi 3,8 kali.
- **Langkah** (`parts/kerangka.py`): sudut lengan atas, siku, dan pergelangan didekatkan ke data grizzly berjalan (Shine dkk., 2017), telapak depan menyerong ke dalam, belikat ikut mengayun.
- **Berdiri**: puncak 2,58 m, titik berat 7-8 cm di belakang ujung jari saat tegak penuh.
- Masih kurang: pergelangan depan kurang menekuk dan kurang mendorong dibanding data, lipatan paha masih tertarik saat berdiri.

Uji: `cek_sendi.py` (sudut sendi terhadap data), `cek_regang.py` (kulit tertarik), `cek_jalan.py`. Pelajaran lengkap ada di `obsidian/26-Cara-Membuat-Hewan-Kuda-dan-Beruang.md`.

## Yang berubah dari versi pertama

- **Bulu**: dulu jambul runcing, berdiri, ujung jauh lebih terang daripada pangkal (terbaca sebagai duri). Sekarang rebah, ujung tidak menguncup, warna pangkal dan ujung berdekatan.
- **Badan**: punggung setinggi punuk, dada dan perut seperti tong, kaki lebih tebal, kepala rendah di depan bahu.
- **Muka**: moncong kotak, hidung menonjol, alis miring, kerut geram, mulut berongga dengan lidah dan 28 gigi.

## Ukuran

| | Model | Data jantan besar (Kodiak) |
|---|---|---|
| Tinggi punuk, tanpa bulu / dengan bulu | 1,42 / 1,49 m | tinggi bahu rata-rata 1,33 m, rentang 1,22-1,52 m |
| Moncong ke ekor (kulit) | 2,51 m | rata-rata 2,44 m, rentang 2,1-3,0 m |
| Lebar badan dengan bulu | 1,01 m | dari foto depan, 0,7 x tinggi |
| Telapak belakang | 0,43 m | 0,21-0,36 m untuk beruang cokelat: **sengaja lebih besar** |

Kepala, telapak, cakar, dan taring dilebihkan sedikit supaya lebih gagah. Sisanya dibaca dari foto berkisi
(pin Pinterest 702350504359773433 dan 263390278199452494, hanya dilihat, tidak disimpan).
Sumber: [Wikipedia, Kodiak bear](https://en.wikipedia.org/wiki/Kodiak_bear), [Safari Club](https://safariclub.org/?p=3489),
[HowStuffWorks](https://animals.howstuffworks.com/mammals/biggest-bear.htm), [Animal Diversity Web](https://animaldiversity.org/accounts/Ursus_arctos).

## Membangun ulang

`./semua.sh` dari nol (sekitar 3 menit), `./semua.sh bulu` bila hanya warna atau bulu yang berubah. Keduanya menimpa `beruang_v2.glb`.
`./semua.sh ringan` hanya membuat ulang `beruang_v2_ringan.glb` dari `data/` yang sudah ada (sekitar 1 menit).
Render: `K=renders ./b.sh rendah --pose Mengaum:0.5`. Bentuk mentah tanpa bulu: `./intip.sh <folder>`.

Anatomi (`parts/tubuh.py`) ditulis dalam satuan kerja dan dikalikan `SK` = 1,22 saat dirakit. Membutuhkan `../kuda_perang/` dan `../manekin/field.py`.
