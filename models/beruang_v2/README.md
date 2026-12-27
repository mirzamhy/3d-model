# Beruang grizzly v2: jantan besar

Versi kedua (27 Desember 2026): lebih besar, lebih berat, dan lebih garang daripada versi pertama.
Tetap sesuai pilihan awal: empat kaki, tanpa zirah, mata terpejam. Versi pertama tidak diubah.

| Berkas | Isi |
|---|---|
| `beruang_v2.glb` | 734.588 segitiga, 3 draw call, 29 tulang, 68,0 MB. Klip `Diam` (4 d), `Jalan` (1,5 d), `Mengaum` (3,6 d), `Berdiri` (6,4 d) |
| `viewer.html` | Penampil Three.js. `python -m http.server 8093` di akar repo, buka `/models/beruang_v2/viewer.html` |
| `renders/` | Gambar Cycles |

Pose dasar tanpa klip: mulut terbuka 27 derajat. Tulang `Rahang` menutupnya. Klip `Jalan` di tempat: majukan **0,67 m per detik**.

`Berdiri`: merunduk, bangkit ke dua kaki, mengaum sambil mengayun cakar, lalu jatuh ke empat kaki. Awal dan akhirnya sama dengan pose `Diam`
di detik 0. Puncaknya 2,66 m, tegak penuh dari detik 2,2 sampai 4,7. Selama itu telapak belakang tidak bergeser dan titik berat isi badan
jatuh sekitar 11 cm di belakang ujung jari (`cek_jalan.py` mengukurnya). Tingginya hasil dari pose badan ini, bukan dari data beruang berdiri.
Bulu diikat per ruas ke kulit di bawahnya (`ikat_bulu.py`) supaya perut yang meregang tidak menelan bulu, dan perut diberi lapisan bulu tambahan (`corak.perut`). Bulu perut tetap tampak lebih panjang
dan tipis saat tegak.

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
Render: `K=renders ./b.sh rendah --pose Mengaum:0.5`. Bentuk mentah tanpa bulu: `./intip.sh <folder>`.

Anatomi (`parts/tubuh.py`) ditulis dalam satuan kerja dan dikalikan `SK` = 1,22 saat dirakit. Membutuhkan `../kuda_perang/` dan `../manekin/field.py`.
