# Kuda Perang

Kuda perang berat (*destrier*) berzirah pelat abad ke-15, dibuat seluruhnya dari kode. Bulu abu-abu berbintik, baja gelap beralur, tepi kuningan berjalin, kain merah bermotif parang, lambang bintang delapan.

Berkas utama: `kuda_perang.glb` (29 MB). Render ada di `renders/`.

## Melihat model

```powershell
python -m http.server 8093 --directory "C:\Mirza Personal\3d-studio-lab"
```

Lalu buka `http://localhost:8093/models/kuda_perang/viewer.html`. Ada tombol gerak dan tombol untuk melepas zirah.

## Isi GLB

| | |
|---|---|
| Ukuran | tinggi 2,14 m sampai ujung telinga, panjang 2,50 m, lebar 0,81 m |
| Satuan | 1 unit = 1 m, tapak kuku di 0, kuda menghadap -Y Blender (+Z di Three.js) |
| Segitiga | 504.520 (badan 121 ribu, rambut 73 ribu, zirah dan perlengkapan 306 ribu) |
| Draw call | 38 |
| Rangka | 35 tulang, paling banyak 4 tulang per titik |
| Klip | `Diam` (4 detik, berulang), `Hentak` (3 detik, kaki depan kiri diangkat) |

Bagian yang bisa disembunyikan sendiri-sendiri: `Zirah_Kepala`, `Zirah_Leher`, `Zirah_Dada`, `Zirah_Pinggul`, `Pelana`, `Kain`, `Kekang`. Tanpa semuanya, kudanya tetap utuh.

## Dasar ukuran

| Ukuran | Model | Sumber |
|---|---|---|
| Tinggi gumba | sekitar 1,58 m (15,2 hands) | Zirah kuda abad 15–16 pas untuk kuda 15–16 hands (analisis Royal Armouries, lewat Wikipedia) |
| Bentuk samping | dibaca dari satu foto kuda Iberia tampak samping | Pinterest |
| Lebar badan | dibaca dari lembar anatomi tiga sisi | Pinterest |

Yang masih perkiraan: tebal tulang kaki (dinaikkan 1,24 kali supaya tampak berat), ukuran tiap pelat zirah, dan letak sendi. Zirahnya rancangan sendiri bergaya Gotik, bukan salinan satu benda museum.

Zirah kuda selengkap ini berasal dari abad ke-15. Penelitian University of Exeter menemukan kebanyakan kuda perang Inggris abad pertengahan jauh lebih kecil, dan tinggi 15–16 hands sangat jarang.

## Keputusan rancangan

- Mata terpejam dan tertutup kubah berlubang. Ini meneruskan aturan "tanpa mata" dari manekin ke hewan.
- Tanduk di dahi adalah hiasan pelat kepala (*chanfron*), bukan bagian kudanya.

## Membangun ulang

`./semua.sh` di Git Bash membangun ulang semuanya. Mengubah zirah saja cukup `python zirah.py`, lalu `bangun.py -- --ekspor`.

| Berkas | Tugas |
|---|---|
| `parts/tubuh.py` | anatomi sebagai medan jarak |
| `bentuk_dasar.py`, `retopo_bl.py`, `rapikan.py` | medan menjadi mesh segi empat |
| `tekstur_kulit.py`, `rambut.py` | bulu, surai, ekor, bulu kaki |
| `zirah.py`, `tekstur_zirah.py` | pelat, pelana, kain, kekang |
| `parts/rangka.py` | tulang, bobot, klip gerak |
| `b.sh` | render uji, contoh `./b.sh hero,kepala --pose Hentak:0.45` |
| `cek_mesh.py`, `cek_jarak.py`, `cek_glb.py` | pemeriksaan |

## Hasil periksa

- Mesh badan satu bagian, tanpa tepi cacat.
- 443 titik badan meleset sampai 59 mm dari bentuk acuannya, semuanya tersembunyi di dalam kuku. Di luar kuku ada 16 titik, paling jauh 7 mm.
- `semua.sh` sudah dicoba dari folder kosong: jumlah segitiga dan ukurannya sama (sekitar 7,5 menit).
- GLB: tanpa segitiga nol, normal rusak, atau bobot yang jumlahnya bukan 1.
- Dimuat di Three.js r178 tanpa galat, kedua klip berjalan.
- `tools/inspect_glb.py` melaporkan `min_z` -1,0. Angka itu berasal dari ikon tulang buatan importir Blender, bukan dari model. `cek_glb.py` membaca berkasnya langsung dan mendapat 0,000.

## Batasan

- Belum ada klip jalan atau lari.
- Saat kaki depan diangkat, kain dada ikut tertarik. Itu bobot tulang, bukan simulasi kain.
- 504 ribu segitiga cocok untuk satu tokoh utama. Untuk banyak kuda di layar perlu versi ringan.

Foto referensi tidak disimpan di sini: [kuda Iberia](https://id.pinterest.com/pin/399976010639165708/), [Destrier](https://en.wikipedia.org/wiki/Destrier), [Exeter: ukuran kuda perang](https://medievalwarhorse.exeter.ac.uk/2022/07/09/the-size-of-a-warhorse/).
