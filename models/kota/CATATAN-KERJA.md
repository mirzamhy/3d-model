# Catatan kerja aset kota (dibaca lagi kalau sesi terputus)

Dimulai 24 Des 2026. Permintaan: aset 3D semua objek kota, 3 tingkat (sederhana, semi, detail), minimal 10 foto acuan
per objek, uji fungsi, beberapa putaran evaluasi terhadap acuan, lalu empat miniatur (kota, perkotaan, pelabuhan, pedesaan).

## Susunan folder
- `alat/daftar_refs.py` daftar objek + kata pencarian, `alat/ambil_refs.py` pengunduh foto Commons (9 permintaan/menit).
- `refs/<objek>/` foto + `credits.json` (pembuat, lisensi, tautan). `tolak.json` = judul yang tidak cocok.
- `lib/` alat pemodelan (dipakai di dalam Blender), `objek/` pembuat model per kategori.
- `glb_v2/<kategori>/<objek>_<sederhana|semi|detail>.glb` hasil (`glb/` = versi lama, dibekukan).

## Aturan
- 1 unit = 1 m, alas di z = 0, maju = +Y Blender (jadi -Z di Three.js), roda dan bagian bergerak = node terpisah.
- Jangan sentuh `models/manekin` dan `models/manusia_polos` (dikerjakan sesi lain).
- Tidak memakai logo merek asli.

## Kemajuan (24 Des, sesi lanjutan)
- `lib/rakit.py` = perakit kendaraan bersama (kulit -> potong lengkung roda, kaca, lampu, gril, trim, celah; sisi kiri boleh berbeda; pintu `lepas`).
- Jadi: mobil_city, mobil_mpv, mobil_sedan, mobil_taksi, mobil_polisi, mobil_suv (`objek/mobil.py`); angkot, ambulans, mobil_pikap, truk_boks (`objek/van.py`); truk_kontainer, kontainer, kontainer_20 (`objek/truk.py`); bus_kota, bus_gandeng, krl, mrt (`objek/bus.py`).
- Kereta: `kepala_rel` = 0,028 m di atas z = 0 (flens roda adalah titik terendah).

## Folder hasil
- `glb/` = versi lama yang dibekukan (272 GLB, 381 MB). Jangan ditimpa atau dihapus.
- `glb_v2/` = versi yang diperbaiki; semua bangunan baru masuk ke sini (`b.sh` dan `bangun.py` sudah default ke `glb_v2`).
- Masjid: dua gaya sama-sama dipakai (lama di `glb/`, baru di `glb_v2/`).

## Kontrak evaluasi (mengikat, ditetapkan pemilik proyek)
Bebas: gaya, tafsir artistik, cara memodelkan, dan jumlah poligon.

1. **Fisik.** Tiap bagian bertumpu atau tersambung ke sesuatu yang nyata (cek tampak samping 90 derajat). Pelat dan stiker berada di luar kulit (celah > 0) dan tidak tertutup spatbor atau knalpot. Fungsi pasca-proses global tidak boleh mengubah mesh yang berputar, bergerak, atau dipakai bersama (`users > 1`).
2. **Simetri, poros, rig.** Tiap mesh `sisi = +1/-1` diperiksa kiri dan kanan di semua cabang tingkat; tidak boleh ada `return` dini yang lupa `pantul()`. Tiap simpul `gerak="putar"` dicek skrip terhadap geometrinya.
3. **Tiga tingkat = tiga konsep.** `sederhana`: siluet dan massa bersih, warna dan roda terbaca. `semi`: maket arsitektur atau produk (kaca gelap, lampu reflektor), tanpa ornamen mikro. `detail`: interior tembus pandang, celah panel, bagian mekanis, tekstur PBR. Geometri 3D untuk siluet dan tepi; pola datar berulang masuk tekstur dan normal map lembut.
4. **Banyak sudut, banyak tingkat** sebelum disebut selesai. Kendaraan `0,8` `180,8` `-35,12` `35,12` plus sederhana dan semi; perabot juga `90,10` dan `30,16`; atap miring dan gedung PBR `-150,24`.
5. **Angka setelah tiap batch:** `python models/kota/alat/periksa.py` (tanah, roda, pelat, poros, melayang, terbalik), lalu `ringkas_periksa.py glb_v2`.
6. **Tidak merusak:** keluaran selalu ke folder pembanding dulu.

Pola kesalahan yang pernah terjadi: bug diam di alat bersama menular ke banyak aset; audit hanya dari satu sudut dan hanya `detail`; geometri 3D penuh untuk pola mikro; LOD dianggap "ruas lebih sedikit"; celah gelap di normal map jadi hitam di bidang miring (nilai tekstur setelah render PBR, bukan dari gambar mentahnya).

## Simpul dan data yang dipakai uji fungsi dan miniatur
- Kapal: `Lambung` di `lib/kapal.py` menghitung sarat, benaman, GM, periode oleng dan angguk; tersimpan sebagai extras di akar GLB. Lunas di z = 0, jadi di air akar diturunkan sebesar `sarat`.
- Derek: `Troli` (geser x), `Kabel` (skala z), `Spreader` (geser z), `Boom` (putar y), `Tali_Boom_*` (arahkan ulang ke `ujung`). Reach stacker: `Boom`, `Boom_Dalam`, `Kepala`, `Hidrolik_*`. Forklift: `Tiang_Condong`, `Tiang_Dalam` (rasio 0,5), `Garpu` (rasio 1).
- Orang (`lib/orang.py`, `objek/warga.py`): `Pinggul > Badan > Kepala`, `Lengan_L/R > Siku`, `Paha_L/R > Lutut > Telapak`; panjang ruas ada di extras. `pengendara` dan `pengemudi` punya simpul `Untuk_<Kendaraan>` yang asalnya sama dengan asal kendaraan itu.
- Kerbau: `Kepala`, `Kaki_FL/FR/RL/RR > Lutut`, `Ekor`.
- Lihat cepat: `node models/kota/alat/potret.mjs keluar.jpg --kolom=3 "glb_v2/<kategori>/<objek>_detail.glb@-35,12"`.

## Status 24 Des 2026, 18.00
- `glb_v2/`: 101 objek x 3 tingkat = 303 GLB (gedung 21, kendaraan 21, rumah 5, jalan 13, perabot 12, alam 13, pelabuhan 13, orang 3).
  Rata-rata segitiga: sederhana 2.532, semi 12.223, detail 35.704.
- Miniatur kota, perkotaan, pelabuhan, pedesaan: `projects/kota-miniatur/` (penampil interaktif, uji tata letak, video).
- Alat baru: `alat/inspeksi_semua.py` (inspeksi `tools/inspect_glb.py` untuk semua GLB), `alat/lembar_inspeksi.py` (lembar tinjauan).
- **Dua penulis di folder yang sama.** Pukul 17.47-17.59 sesi paralel mengubah `lib/kit.py`, `lib/rakit.py`, `lib/kendaraan.py`,
  `lib/roda_dua.py`, `objek/{mobil,van,truk,bus,motor,sepeda,bajaj}.py`, dan tekstur, lalu membangun ulang semua kendaraan: lampu LED, ban bertulisan,
  kaliper, layar, spion dalam, lencana karangan. Hasilnya sudah diuji ulang (putaran 8). Kelima video dirender ulang pukul 18.13 dengan model akhir.
  Sebelum mengubah `lib/`, cek dulu apakah ada yang sedang menulis: `git status` dan waktu ubah berkas.

## Putaran evaluasi desain (sebelum -> sesudah)
| Putaran | Dilihat dengan | Cacat yang ditemukan | Perbaikan |
|---|---|---|---|
| 1. Bentuk mobil dan van | foto samping/depan vs render | dinding peti kemas terbalik, kaca depan pikap terpotong, jendela feri salah | arah muka, batas masker kaca, jendela dibuat ulang |
| 2. Roda dua dan tiga | foto samping yang diukur porosnya | bak, kap, dan setang becak tidak cocok; foto acuan salah objek (mobil Honda Beat) | becak ditulis ulang dari foto; foto salah masuk `tolak.json` |
| 3. Angka semua objek (`periksa.py`) | muka terbalik, melayang, poros | 700 muka terbalik (654 dari satu fungsi cermin), piringan rem, spatbor, gagang pintu kiri; lampu dan spion tanpa penyangga | satu perbaikan di fungsi cermin; gantungan, penyangga, lengan ditambah |
| 4. Kolong dan tingkat sederhana | sudut bawah, tiga tingkat bersebelahan | sasis menembus kulit, lengkung roda bergerigi, velg berbentuk bintang | `x_kulit()`, potongan tepat `belah_cembung`, velg cakram |
| 5. Gedung, orang, kerbau vs foto | lembar banding | proporsi ruko/mal/gereja, atap pasar, warna genteng; figur orang | dibuat ulang; orang tanpa mata, ukuran tubuh dari data |
| 6. Miniatur (`uji.mjs` + papan cerita) | simulasi lalu lintas, 12 shot | truk tenggelam di dermaga, peti melayang, peti derek menembus tumpukan, pohon di jalan desa, feri memotong jalur perahu, ambulans di dalam rumah sakit, kamera menembus tiang | tinggi dek, sasis tunggu, `naik: 8`, tata letak dan rute digeser |
| 7. Inspeksi 303 GLB (16 gambar per file) | clay, wireframe, zebra, PBR, dipotong rapat | jendela gedung sederhana berkedip (celah 2 cm); papan jurusan bus lebih pendek dari teksnya | celah 5 cm (menara setback 14 cm); papan bus dilebarkan |
| 8. Kendaraan sesudah pembaruan sesi paralel | `periksa.py`, `uji.mjs`, gambar | ujung knalpot 5 mobil menggantung 4 cm dari pipanya | ujung pipa dipanjangkan; 63/63 bersih |
| 9. Video dari MP4 | frame hasil encode | sawah seperti papan catur | satu teras satu musim tanam; bagian pedesaan dirender ulang |

Foto acuan: 1.101 foto terkurasi untuk 91 objek, semuanya >= 10 (hitung ulang: `alat/hitung_refs.py`). Rumah tipe 36 hanya punya satu foto deret rumah subsidi; sisanya rumah kecil sejenis.
Angka terakhir: uji gerak 586/586 di tiga tingkat, kelompok kendaraan dan kereta (321) diulang sesudah dibangun ulang; inspeksi 303/303 tanpa galat; tata letak 164 benda bergerak di empat peta, nol tabrakan.
`min_z` tidak nol hanya pada figur duduk (pengemudi, pengendara, asalnya mengikuti kendaraan) dan <= 1,7 mm pada traktor_tangan, bangku_sederhana, dan derek_rtg_detail.

## Nilai yang belum diverifikasi (dari ingatan, bukan sumber)
zebra cross 30 cm, ubin pemandu 30x30, putus-putus marka, jarak bogie KRL, MRT 20 x 2,95 m, sudut caster dan trail motor, jarak sumbu Canter 3.350,
ukuran city car/sedan/SUV, becak, sepeda, bus gandeng 18 m, tinggi JPO 5,1-5,2 m, tiang lampu 9 m, tiang listrik 11 m dan lendut kabel 1,6 %,
semua ukuran dan laju kapal, ukuran peti kemas ISO, bentang RTG 23,47 m, tinggi lantai gedung, modul kaca 1,45 m, sudut atap, jalan layang 8 m, tikungan R 14 m.
