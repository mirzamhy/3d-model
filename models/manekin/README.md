# Manekin

Delapan manekin 3D bertulang dengan 19 gerakan. Tidak ada satu pun yang punya mata: stickman dan polos berwajah kosong, semi detail punya hidung, bibir, telinga, dan kelopak yang tertutup rapat tanpa bola mata di baliknya, sedangkan tanpa mata punya rongga mulus tanpa kelopak di bawah tepi alis yang tegas.

| File | Tinggi | Titik | Tulang |
|---|---|---|---|
| `stick_pria.glb`, `stick_wanita.glb` | 178 cm, 166 cm | 13.586 | 38 |
| `polos_pria.glb`, `polos_wanita.glb` | 178 cm, 166 cm | 35.314 | 68 |
| `semi_pria.glb`, `semi_wanita.glb` | 178 cm, 166 cm | 48.778 | 68 |
| `tanpa_mata_pria.glb`, `tanpa_mata_wanita.glb` | 178 cm, 166 cm | 48.778 | 68 |
| `ekspresi_pria.glb`, `ekspresi_wanita.glb` | 178 cm, 166 cm | sekitar 65.367 dan 55.139 | 68 |

1 unit = 1 meter, telapak kaki di lantai, wajah menghadap `+Z` di Three.js (`-Y` di Blender).

## Melihat

Jalankan di folder `3d-studio-lab`, lalu buka <http://localhost:8093/models/manekin/viewer.html>.

```powershell
python -m http.server 8093
```

Spasi untuk putar atau jeda, panah kiri dan kanan untuk maju per frame. `window.seek(t)` membekukan gerakan di detik ke-`t` untuk render video.

## Wajah tanpa mata

`tanpa_mata_*.glb` dibuat dari `semi_*.glb`. Hanya sekitar 4 ribu titik di wajah yang bergeser; badan, tulang, dan gerakannya sama persis. Untuk membuat ulang:

```powershell
python tanpa_mata.py
```

```powershell
python uji.py tanpa_mata_pria tanpa_mata_wanita
```

- **Diukur dari foto manekin toko yang dipilih**, dengan jarak dagu ke ubun sebagai penggaris: tinggi dan lengkung tepi alis, panjang bidang di bawahnya sampai dekat pelipis, dan letak titik terdalam.
- **Disetel dengan mata** terhadap foto yang sama: dalamnya rongga dan tonjolan alis. Satu foto dari depan tidak memberi ukuran kedalaman.
- Hidung, bibir, telinga, dan bentuk kepala tetap milik manekin semi detail. Lipatan kecil di pipi dan dagu diratakan.
- Alisnya hanya tonjolan, tanpa rambut alis. Rambut dan kerudung belum ada untuk manekin ini.

### Ekspresi

`ekspresi_*.glb` adalah manekin tanpa mata yang sama, ditambah alis timbul, mulut yang bisa terbuka, dan enam ekspresi: senyum, marah, sedih, kaget, kesakitan, teriak. Di dalam file, tiap ekspresi adalah *morph target* dengan kekuatan 0 sampai 1, jadi bisa dipakai bersama semua gerakan. Di penampil, pilih "Tanpa mata", lalu menu "Ekspresi".

```powershell
python ekspresi.py
```

- **Dari data:** arah dan bentuk gerak kulit, rongga mulut, dan gigi berasal dari *base mesh* MakeHuman (CC0), disimpan di `ekspresi_data.npz`. Gerak kelopak mata tidak dipakai.
- **Disetel dengan mata:** kekuatan tiap gerak di setiap ekspresi, kemiringan kepala, dan bentuk alis timbul. Kelompok ototnya mengikuti kebiasaan FACS, tetapi angkanya bukan hasil ukur orang.
- **Senyum** dicocokkan dengan angka senyum orang: sudut bibir bergerak 45° dari datar (orang rata-rata sekitar 40°) dan mulut melebar 25% di pria, 27% di wanita (orang 20-an tahun sekitar 23% dan 29%). Angka orangnya dari ringkasan pencarian (jurnal gigi 2019 dan satu tesis), makalah lengkapnya tidak bisa dibuka. Pipinya ikut naik, dan kulit di samping mulut diratakan supaya tidak berkerut.
- Lebar barisan gigi dikecilkan ke sekitar 60 mm, dan gigi geraham dibuang karena tampak seperti balok di sudut mulut.
- Kemiringan kepala tersimpan di `extras.kepala` pada mesh (derajat: menunduk, miring) dan dijalankan oleh penampil. Program lain harus menerapkannya sendiri.
- `uji.py` belum membaca file ini. Tulang, gerakan, dan badan di bawah kepala sama dengan `tanpa_mata_*`, yang lolos uji.

## Rambut

Enam belas gaya ada di folder `rambut/`, masing-masing dalam versi detail dan versi sederhana. Tiap file berisi manekin, rambut, dan 19 gerakan. Enam file manekin aslinya tidak diubah.

### Versi detail

Hanya untuk manekin semi detail. Rambutnya dari helai bertekstur.

| File | Gaya | Segitiga rambut | Tulang rambut |
|---|---|---|---|
| `semi_pria_P3.glb` | Low taper fade | 133 ribu | tidak ada |
| `semi_pria_P7.glb` | French crop | 138 ribu | tidak ada |
| `semi_pria_P8.glb` | Spiky | 225 ribu | tidak ada |
| `semi_pria_P11.glb` | Slick back | 176 ribu | tidak ada |
| `semi_pria_P12.glb` | Side part | 139 ribu | tidak ada |
| `semi_pria_P14.glb` | Curtain | 229 ribu | tidak ada |
| `semi_wanita_W2.glb` | Bob | 148 ribu | 22 |
| `semi_wanita_W6.glb` | Lurus rata | 213 ribu | 49 |
| `semi_wanita_W7.glb` | Bergelombang | 276 ribu | 49 |
| `semi_wanita_W11.glb` | Ekor kuda | 192 ribu | 8 |
| `semi_wanita_W12.glb` | Kuncir dua | 239 ribu | 14 |
| `semi_wanita_W15.glb` | Cepol tinggi | 280 ribu | tidak ada |
| `semi_wanita_W18.glb` | Kuncir dua pendek | 245 ribu | 6 |
| `semi_wanita_W19.glb` | Gelombang sebahu | 274 ribu | 33 |
| `semi_wanita_W20.glb` | Lurus layer ke depan | 373 ribu | 66 |
| `semi_wanita_W21.glb` | Gelombang ke depan | 363 ribu | 66 |

Di dua gaya terakhir, rambut dari samping kepala jatuh ke depan bahu sampai dada dan sisanya ke punggung.

### Versi sederhana

Keenam belas gaya yang sama di `rambut/sederhana/`, jadi 32 file. Bentuknya berbeda menurut manekinnya:

- **Manekin semi detail** (`semi_<pria/wanita>_<kode>.glb`): satu bentuk padat dengan alur searah sisiran.
- **Manekin polos** (`polos_<pria/wanita>_<kode>.glb`): gaya *low poly*, disesuaikan per gaya. Tabelnya di bawah.

| Bentuk di manekin polos | Gaya |
|---|---|
| Helai besar di atas dasar tipis | P3, P14, W2 (ujung rata), W7, W19, W20, W21 |
| Duri kerucut | P8 |
| Kepala licin, hanya ujung kunciran yang berhelai | W11, W12, W18 |
| Licin dengan alur halus | P7, P11, P12, W6, W15 |

Pilihan bentuk per gaya ada di tabel `LOOKS` di `rambut/helai_besar.py`: jarak helai, tebal, runcing ujung, dan gelombangnya. Angka itu disetel dengan mata terhadap contoh gambar dan video low poly. Panjang dan garis luar rambutnya tetap dihitung dari data gaya yang sama dengan versi detail.

Rambut di manekin polos 7 sampai 18 ribu segitiga, di manekin semi detail 13 sampai 18 ribu, ditambah lapisan warna di kulit kepala 9 sampai 14 ribu. Ukuran file 5 sampai 10 MB, sedangkan versi detail 16 sampai 35 MB. Rambut yang menggantung tetap berayun: tulang dan geraknya diambil dari file versi detailnya, jadi versi detail harus dibuat lebih dulu.

### Di penampil dan warnanya

Pilih lewat bagian Rambut; tombol Detail dan Sederhana di situ mengganti versinya. Manekin polos hanya punya versi sederhana, dan stickman tidak punya rambut. Alamat `#semi_berdua/Lari/P3,W6` membuka gaya itu langsung, `#semi_berdua/Lari/P3-hitam,W6-pirang` sekaligus dengan warnanya, dan `/sederhana` di belakangnya membuka versi sederhana. Foto acuan yang dipakai memilih gaya ada di `rambut/referensi.html`; fotonya hanya ditautkan, tidak disimpan di sini.

Pilihan Warna di penampil hanya mengubah tampilan; file `.glb` tetap berwarna bawaan. Kode warnanya: `hitam`, `cokelat_tua`, `cokelat`, `cokelat_muda`, `kemerahan`, `pirang_tua`, `pirang`, `beruban`.

- **Sumber angka:** tabel I di [paten US 6330341 B1](https://patents.google.com/patent/US6330341), yang membagi warna rambut asli menurut hasil ukur alat (Hunter L, a, b). Yang dipakai adalah tengah kisaran tiap kategori. Hitam dan beruban kisarannya terbuka ke satu sisi, jadi keduanya dibuat netral, dan hitam memakai batas paling terangnya.
- **Rambut merah menyala belum ada**, karena kisarannya di tabel itu terlalu lebar untuk diambil satu angka.
- **Penyesuaian layar:** tekstur dan bayangan helai menyisakan rata-rata 0,353 dari warna bahan (diukur di 12 gaya dari enam arah, 0,333 sampai 0,369), jadi warna bahan dibagi angka itu. Untuk versi sederhana angkanya 0,835 (rata-rata bayangan di permukaan rambut padat). Rambut yang diwarnai juga tidak melewati kurva nada penampil, karena kurva itu menggelapkan warna tua.

### Membuat ulang dan menguji rambut

Satu atau beberapa gaya, dari folder `rambut`:

```powershell
python buat_rambut.py P3 W6
```

```powershell
python uji_rambut.py P3 W6
```

Versi sederhana:

```powershell
python buat_sederhana.py P3 W6 --badan semi,polos
```

```powershell
python uji_rambut.py semi/P3 polos/W6
```

`python uji_rambut.py --sederhana` menguji 32 file sederhana sekaligus.

Rambut yang menggantung perlu satu langkah lagi setelah dibuat, yaitu hitungan ayunannya:

```powershell
python ayunkan.py W21 semi/W21 polos/W21
```

`ayunkan.py` hanya mengganti putaran tulang rambut; bentuk, warna, dan gerakan manekin tetap sama persis. Tanpa nama gaya, semua rambut panjang dihitung ulang (27 file, lebih dari satu jam). Tambahkan `--coba` untuk menulis ke file `_coba_` dulu, atau `--gerakan Lari,Lompat` untuk beberapa gerakan saja. Hitungannya ada di `luwes.py`: 60 pose per detik dengan 8 langkah kecil di antaranya, dan permukaan rambutnya sendiri yang ditahan kulit. Di versi sederhana W20 dan W21, sekitar seratus titik di lapisan bawah rambut diikatkan ke kulit tengkuk supaya tidak tertelan saat leher menunduk; bentuk diamnya tetap. Kalau memori laptop terbatas, kurangi jumlah proses dengan `$env:PEKERJA = 3`.

Untuk mencoba bentuk saja, tambahkan `--bentuk` pada perintah buat: hasilnya masuk ke file berawalan `_coba_` tanpa ayunan, dan file jadinya tidak tersentuh.

Uji membaca balik file jadinya. Untuk rambut yang berayun, 19 gerakan diperiksa 60 kali per detik, dengan titik dari seluruh permukaan rambut termasuk tepi helainya: tembus kulit paling banyak 8 mm dan paling banyak 0,1 persen titik lebih dalam dari 3 mm, tidak menyentuh lantai, awal dan akhir gerakan menyambung (1 mm), tidak bergetar lebih keras daripada tubuhnya sendiri, dan tidak ada helai yang terlipat tajam (tekukan antar ruas paling banyak 50 derajat lebih dari posisi diam). Rambut yang tidak berayun (semua gaya pria dan cepol) diperiksa di 19 gerakan, setiap empat frame dari 30 per detik, karena leher dan bahu tetap bisa menyentuhnya. Rambut tengkuk Curtain ikut lentur bersama kulit leher. Hasilnya di `rambut/hasil_uji_rambut.json`.

Asal angka rambut:

- **Diukur dari foto acuan**, dengan tinggi telinga manekin sebagai penggaris (lebar kepala untuk Kuncir dua pendek dan Gelombang sebahu): tebal di atas dan samping, letak ujung poni, garis tengkuk, panjang, dan lebar. Fotonya bukan foto ukur, jadi anggap ketelitiannya beberapa milimeter untuk rambut pendek dan beberapa sentimeter untuk rambut panjang.
- **Disetel dengan mata** terhadap foto yang sama: arah sisir, pusaran, warna, dan lebar tiap helai.
- **Ayunan** dihitung dengan gravitasi 9,81 m/s². Di gerakan Jalan dan Lari ada angin dari depan secepat lantainya (1,23 dan 2,77 m/s di manekin wanita semi, dihitung dari kaki yang menapak). Hambatan udara, naik turunnya angin, gesekan di kulit, dan kekakuan rambut disetel sampai geraknya wajar, bukan hasil ukur.

Kalau rambut dipakai di Three.js, jangan nyalakan `alphaToCoverage`: muncul bintik putih di tepi helai.

## Kerudung

Lima kerudung ada di folder `kerudung/`, untuk manekin wanita. Tiap file berisi manekin, kerudung, dan 19 gerakan.

| Kode | Jenis | Ukuran kain |
|---|---|---|
| K1 | Pashmina | sekitar 180 x 75 cm |
| K2 | Pashmina viscose, kainnya lebih jatuh | sekitar 180 x 75 cm |
| K3 | Segi empat, dilipat segitiga | 115 x 115 cm |
| K4 | Lilit leher | melilit rapat, tidak berayun |
| K5 | Selendang gradasi, ujungnya di dada | sekitar 180 x 75 cm |

- `semi_wanita_<kode>.glb`: versi detail untuk manekin semi detail.
- `sederhana/semi_wanita_<kode>.glb` dan `sederhana/polos_wanita_<kode>.glb`: versi sederhana untuk kedua manekin.

Cara melilit dan jatuhnya kain mengikuti foto contoh. Ukuran kain memakai ukuran yang umum dijual ([pashmina](https://id.my-best.com/136420), [segi empat](https://productnation.co/id/2091/hijab-pashmina-segi-empat-terbaru-indonesia/)); itu bukan standar resmi. Tepi kain di atas lengan dibuat pendek supaya tidak tersangkut saat tangan diangkat. Lipatan, tebal, dan kekakuan kain disetel dengan mata.

Di penampil, kerudung ada di daftar yang sama dengan rambut wanita. Alamat `#semi_wanita/Diam/K4-marun` membukanya langsung. Warna: `ungu_muda`, `marun`, `krem`, `putih_tulang`, `cokelat`. K5 bergradasi, jadi warnanya tidak bisa diganti.

Membuat ulang dan menguji, dari folder `kerudung`:

```powershell
python buat_kerudung.py K1 K3
```

```powershell
python uji_kerudung.py K1 semi/K1 polos/K1
```

Untuk mencoba bentuk saja tambahkan `--bentuk`. Kalau memori laptop sedikit, kecilkan jumlah proses dulu dengan `$env:PEKERJA = 3`. Batas ujinya sama dengan rambut, ditambah pemeriksaan kain remuk di versi sederhana (paling banyak 2 persen lipatan patah); hasilnya di `kerudung/hasil_uji_kerudung.json`.

Kain yang jatuh di sisi lengan yang salah bisa menembus atau tersentak. Karena itu gerakan yang nilainya buruk dihitung ulang dengan tebal kain sedikit berbeda (0,8, 1,2, lalu 0,6 kali), dan hasil terbaik yang dipakai.

Dari 285 uji (5 kerudung, 3 versi, 19 gerakan), 278 lulus. K1, K3, dan K4 lulus semua. Yang tersisa:

- K2 dan K5 di Uji Kepala, saat mendongak: kain masuk pundak 8,1 sampai 9,3 mm, batasnya 8 mm. Di K2 hanya versi semi, di K5 ketiga versi.
- K5 sederhana manekin semi di Uji Lengan: lipatan patah 2,1 persen, batasnya 2 persen.
- K5 polos di Jongkok: satu sentakan kain.

Di semua kerudung yang berayun, kain di bahu masih berkerut agak kasar saat kedua lengan lurus ke atas.

## Membuat ulang

```powershell
python buat.py
```

```powershell
python uji.py
```

```powershell
python ukur.py
```

`buat.py` menulis enam `.glb` dan `gerakan.json` (kecepatan lantai, kursi, kotak, bola). `uji.py` membaca balik file jadinya dan memeriksa setiap frame. `ukur.py` mengukur lingkar badan di file jadinya. Perlu numpy dan scipy. Blender tidak dipakai untuk membuat.

## Batas lolos uji

Diperiksa pada kulit di setiap frame, dan hasil lengkapnya ada di `hasil_uji.json`.

| Yang diuji | Batas |
|---|---|
| Kulit di bawah lantai | 2 mm |
| Kaki tergeser saat menapak | 5,5 mm per frame |
| Sambungan awal dan akhir gerakan | 1 mm |
| Hentakan satu frame | 5 mm |
| Bagian tubuh saling menembus | 3 mm, jari 4 mm |
| Daging menekan di lipatan sendi (siku, lutut, pinggul, ketiak) | 20 mm |
| Kursi, kotak, dan bola | 5 mm |
| Keseimbangan di gerakan yang diam di tempat | titik berat di atas tumpuan |

Saat mendarat dari lompat, kaki memang berhenti mendadak di lantai keras. Hentakan kaki di 5 frame itu dicatat terpisah (`mendarat`) dan tidak dinilai; badan, kepala, dan lengan tetap dinilai.

## Asal angka

Dari pengukuran:

- **Ukuran tubuh:** ANSUR II (2012), rata-rata 327 pria setinggi 173 sampai 183 cm dan 233 wanita setinggi 161 sampai 171 cm, semuanya berbadan sedang. Angkanya di `measurements.json`. Sumber: <https://www.openlab.psu.edu/ansur2/>
- **Bentuk anatomi:** *base mesh* MakeHuman, lisensi CC0, disetel sampai ukurannya sama dengan ANSUR II. Sumber: <https://static.makehumancommunity.org/about/license.html>
- **Jatuh dan melompat:** gravitasi 9,81 m/s².

Bukan dari pengukuran yang aku cek ulang ke sumbernya:

- Massa tiap bagian tubuh, letak sendi bahu, dan pembagian ruas jari memakai angka de Leva 1996 dan literatur sejenis yang ditulis dari ingatan.
- Kurva langkah jalan dan lari, serta sudut dan waktu setiap gerakan, disusun tangan lalu diuji.
- Lengan rileks memakai 0,92 (biseps) dan 0,96 (lengan bawah) dari ukuran ANSUR II yang diambil saat otot dikencangkan.
- Tinggi kepala dari dagu ke ubun-ubun (231 dan 217 mm) diturunkan dari ukuran lain.
- Stickman memakai ukuran ANSUR II dikali faktor gaya, misalnya kepala lebih lebar 15 sampai 18 persen. Faktor itu pilihan desain.

Selisih ukuran jadi dengan ANSUR II ada di `hasil_ukur.json`. Yang paling jauh: lebar pinggul (+4,5 sampai +5,7 persen) dan lingkar dada pria (+4,7 persen). Manekin diukur dengan lengan terbuka dan kaki agak renggang, sedangkan ANSUR II dengan lengan turun dan kaki rapat, jadi sebagian selisihnya dari posisi.

## Foto acuan

`refs/` berisi 25 foto acuan pose, dengan asal dan lisensi di `refs/sources.json`. Empat di antaranya berlisensi CC BY atau CC BY-SA (`lempar`, `melambai`, `tepuk_tangan`, `overhead_gymnast`), jadi nama pembuatnya wajib dicantumkan kalau folder itu dipublikasikan. Foto-foto itu tidak masuk ke dalam file model.

## Petinju

`petinju/buat_petinju.py` memakaikan sarung, singlet, celana, dan sepatu tinju ke `rambut/semi_pria_P7.glb`, lalu menulis `petinju.glb` ke repo `boxing`. File manekin dan rambutnya tidak diubah.

`petinju/otot.py` menghitung otot badan dan menyimpannya di `petinju/otot.npz`; `buat_petinju.py` memakainya sebelum baju dipasang. Sasarannya lingkar badan tiga petinju (sumber di dalam file) yang diskalakan ke 1,78 m. Skrip itu butuh data MPFB, tetapi hanya kalau ototnya mau dihitung ulang.

Hasilnya tanpa klip gerakan, karena game menggerakkan tulangnya sendiri.
