# Catatan kerja aset kota (dibaca lagi kalau sesi terputus)

Dimulai 24 Des 2026. Permintaan: aset 3D semua objek kota, 3 tingkat (sederhana, semi, detail), minimal 10 foto acuan
per objek, uji fungsi, beberapa putaran evaluasi terhadap acuan, lalu empat miniatur (kota, perkotaan, pelabuhan, pedesaan).

## Susunan folder
- `alat/daftar_refs.py` daftar objek + kata pencarian, `alat/ambil_refs.py` pengunduh foto Commons (9 permintaan/menit).
- `refs/<objek>/` foto + `credits.json` (pembuat, lisensi, tautan). `tolak.json` = judul yang tidak cocok.
- `lib/` alat pemodelan (dipakai di dalam Blender), `objek/` pembuat model per kategori.
- `glb/<kategori>/<objek>_<sederhana|semi|detail>.glb` hasil.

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
