# Beruang grizzly

Grizzly semi-realistis, empat kaki, tanpa zirah, mata terpejam (pilihan user, 27 Desember 2026).

| Berkas | Isi |
|---|---|
| `beruang.glb` | Model jadi: 480.448 segitiga, 3 draw call, 28 tulang, klip `Diam` (4 detik) dan `Jalan` (1,2 detik), 43,9 MB |
| `viewer.html` | Penampil Three.js. Jalankan `python -m http.server 8093` di akar repo, buka `/models/beruang/viewer.html` |
| `referensi.html` | Halaman foto acuan yang dipakai saat memilih (foto hanya ditautkan, tidak disimpan) |
| `renders/` | Gambar Cycles |

Node `Bulu_Badan` dan `Bulu_Kepala` terpisah dari `Beruang_Kulit`, jadi bulu bisa dimatikan.
Klip `Jalan` berjalan di tempat. Supaya telapak tidak menggelincir, majukan beruang **0,70 m per detik** pada kecepatan normal.

## Ukuran

Satuan meter, telapak tepat di Z = 0, menghadap -Y di Blender (+Z di Three.js).

| | Model | Data beruang cokelat |
|---|---|---|
| Tinggi punuk, tanpa bulu / dengan bulu | 1,10 / 1,19 m | tinggi bahu 0,90-1,50 m |
| Moncong ke ujung ekor (kulit) | 1,80 m | 1,4-2,8 m |
| Telapak belakang | 0,31 m | 0,21-0,36 m |

Proporsi badan, muka, dan kaki dibaca dari foto tampak samping, depan, dan profil kepala yang diberi kisi di browser. Lebar badan dan kepala
diperkirakan dari satu foto depan dan satu lembar anatomi, jadi kurang pasti dibanding ukuran tampak samping.

Sumber ukuran: [Animal Diversity Web](https://animaldiversity.org/accounts/Ursus_arctos),
[San Diego Zoo](https://ielc.libguides.com/sdzg/factsheets/brownbear/characteristics),
[Bear Biology](https://www.bearbiology.org/the-eight-bear-species/ursus-arctos-brown-bear/).

## Membangun ulang

`./semua.sh` dari nol (sekitar 5 menit), `./semua.sh bulu` bila hanya warna atau bulu yang berubah. Render: `./b.sh hero --pose Jalan:0.22`.

1. `parts/tubuh.py` anatomi sebagai medan jarak -> `bentuk_dasar.py` -> QuadriFlow -> `rapikan.py` (muka, telinga, jari dirapatkan)
2. `kulit.py` menambah cakar (`parts/kuku.py`) dan meratakan telapak; `uv_pulau.py` + `uv_bl.py` membuat UV
3. `parts/corak.py` peta arah, panjang, dan warna bulu, dipakai `tekstur_kulit.py` dan `rambut.py` (66 ribu lembar jambul)
4. `parts/kerangka.py` rangka dan klip dengan IK; `parts/susun.py` + `bangun.py` merakit

Memakai alat dari `../kuda_perang/` (`parts/bentuk.py`, `raster.py`, `rangka.py`, `rakit.py`, `bahan.py`, `studio.py`, `retopo_bl.py`, `cek_*.py`) dan
`../manekin/field.py`. Folder itu harus tetap ada untuk membangun ulang; `beruang.glb` sendiri tidak bergantung pada apa pun.
