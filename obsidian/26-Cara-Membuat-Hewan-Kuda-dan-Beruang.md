---
title: Cara Membuat Hewan (Kuda dan Beruang)
tags: [hewan, model-3d, anatomi, rigging, animasi, blender, sop, troubleshooting]
created: 2026-12-27
---
# 26 — Cara Membuat Hewan (Kuda dan Beruang)

Cara membuat kuda perang dan beruang grizzly dari kode, dari ukuran sampai GLB. Isi utamanya anatomi: letak sendi, arah tekuk, dan bagian kulit yang ikut tulang tertentu. Hampir semua gerakan aneh yang sempat terjadi berasal dari tiga hal itu.

Kembali ke [[Home]] · Alur kendaraan: [[24-Alur-Kerja-Kendaraan-Detail]] · Foto acuan: [[16-Papan-Referensi]] · Katalog: [[22-Katalog-Model-3D-dan-Manajemen-Proyek]]

![[attachments/hewan/beruang_ringan.jpg]]

## Hasil sekarang

| Model | Berkas | Segitiga | Ukuran | Klip |
| :--- | :--- | ---: | ---: | :--- |
| Beruang ringan | [beruang_v2_ringan.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/beruang_v2/beruang_v2_ringan.glb) | 93.234 | 9,2 MB | Diam, Jalan, Mengaum, Berdiri |
| Beruang penuh | [beruang_v2.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/beruang_v2/beruang_v2.glb) | 734.588 | 68,0 MB | sama, **masih memakai gerakan lama** |
| Kuda perang | [kuda_perang.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/kuda_perang/kuda_perang.glb) | 504.520 | 29 MB | Diam, Hentak |

Rincian dan cara membangun ulang: [README beruang](file:///C:/Mirza%20Personal/3d-studio-lab/models/beruang_v2/README.md), [README kuda](file:///C:/Mirza%20Personal/3d-studio-lab/models/kuda_perang/README.md).

## Anatomi dulu, baru gerak

![[attachments/hewan/rangka_beruang_kuda.jpg]]

*Rangka yang dipakai di model. Merah kaki depan, biru kaki belakang, abu-abu tulang belakang.*

### Yang sama di kuda dan beruang

- **Kaki depan punya belikat.** Urutannya belikat, lengan atas, lengan bawah, telapak. Belikat miring ke depan-bawah sampai sendi bahu, lalu lengan atas balik ke belakang sampai siku. Bentuknya zigzag, bukan tiang lurus.
- **Siku menunjuk ke belakang, lutut menunjuk ke depan.** Keduanya menempel dekat badan, jadi mudah salah dikira pangkal kaki.
- **"Lutut" depan kuda itu pergelangan, dan "lutut" belakang yang menekuk ke belakang itu tumit.** Lutut aslinya di dekat perut.
- **Belikat ikut mengayun.** Tidak ada tulang selangka yang menguncinya ke badan, jadi belikat meluncur di atas rusuk. Kalau belikat diam, langkahnya pendek dan bahunya kaku.

### Yang berbeda

| Bagian | Beruang | Kuda |
| :--- | :--- | :--- |
| Yang menapak | telapak, tumit belakang ikut turun | ujung satu jari (kuku) |
| Kaki bawah | pendek, tebal, berbulu | panjang, tipis, hampir tanpa otot |
| Telapak depan | menyerong ke dalam, sisi luar mendarat lebih dulu | lurus ke depan |
| Sendi tambahan | tidak ada | sendi peluru di atas kuku, melentur saat dibebani |
| Punggung | lentur, punuk otot di atas bahu | jauh lebih kaku, terutama di bawah pelana |
| Bisa berdiri dua kaki | ya, tumitnya lebar dan rata | hanya sebentar (*rearing*) |

### Perut milik badan, bukan milik kaki

Ini penyebab terbesar gerakan beruang yang aneh. Bobot otomatis (*heat weights*) memberi kulit ke tulang terdekat. Pada badan gemuk, tulang yang terdekat dari perut adalah tulang kaki. Saat beruang berdiri, kulit perut tertarik paha dan lengan sampai 15 kali panjang aslinya.

![[attachments/hewan/bobot_perut.jpg]]

Perbaikannya ada di `anatomi()` dalam [susun.py](file:///C:/Mirza%20Personal/3d-studio-lab/models/beruang_v2/parts/susun.py):

1. Tulang kaki hanya boleh memegang kulit setebal kakinya sendiri.
2. Sisanya diberikan ke panggul, punggung, dan dada menurut letaknya.
3. Batasnya dihaluskan, tetapi telapak dan muka tidak ikut dihaluskan.
4. Paling banyak empat tulang per titik. Potong dengan mengurangi semua bobot sebesar bobot kelima, supaya tidak ada loncatan.

## Data gerak yang dipakai

Pembandingnya grizzly sungguhan yang berjalan di atas pelat gaya (Shine dkk., 2017: empat betina dewasa, rata-rata 169 kg). Angka dibaca dari grafik, jadi ketelitiannya beberapa derajat. Kolomnya bagian fase menapak, dari telapak mendarat sampai lepas.

| Sendi kaki depan | | 0% | 25% | 50% | 75% | 100% |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Lengan atas terhadap garis datar | asli | 85 | 60 | 43 | 35 | 22 |
| | gerakan lama | 96 | 82 | 63 | 46 | 41 |
| | **sekarang** | 82 | 70 | 54 | 38 | 39 |
| Siku | asli | 150 | 141 | 143 | 152 | 130 |
| | gerakan lama | 160 | 156 | 142 | 131 | 130 |
| | **sekarang** | 139 | 146 | 143 | 137 | 139 |
| Pergelangan | asli | 130 | 117 | 108 | 105 | 200 |
| | gerakan lama | 146 | 136 | 131 | 130 | 142 |
| | **sekarang** | 147 | 134 | 121 | 121 | 162 |

Yang dipelajari dari data itu:

- **Siku hampir tidak menekuk selama menapak.** Yang bekerja lengan atas dan pergelangan. Kaki depan yang banyak menekuk di siku terlihat lembek.
- **Telapak depan masuk ke dalam** sekitar 31 derajat terhadap lengan bawah saat berjalan. Sisi luarnya menyentuh tanah lebih dulu (abstrak SICB, dua beruang).
- **Beruang tidak berlari kecil seperti kuda.** Dari jalan ia pindah ke jalan cepat (*running walk*) dengan urutan kaki yang sama, lalu *canter*.
- **Kuda yearling berjalan datar:** pergelangan depan bergerak sekitar 54 derajat, tumit 40, sendi peluru depan 45 dan belakang 60. Angka ini dari cuplikan pencarian dan belum dipakai, karena kudanya belum punya klip jalan.
- Pada mamalia kecil, belikat dan paha memberi lebih dari separuh dorongan langkah (Fischer dkk., 2002). Kuda dan beruang jauh lebih besar, jadi ini hanya petunjuk arah.

## Urutan kerja

1. **Tetapkan individunya.** Jantan besar, bukan "beruang" umum. Catat tinggi bahu, panjang, dan lebar dari data.
2. **Lihat foto samping dan depan yang berkisi.** Baca proporsinya. Foto cukup dilihat dan ditautkan.
3. **Tandai sendi sebelum membentuk badan.** Bahu, siku, pergelangan, panggul, lutut, tumit, pangkal jari. Cocokkan dengan gambar rangka di atas.
4. **Bentuk badan sebagai medan jarak (*SDF*).** Massa besar dulu: tong dada, punuk, paha. Baru otot, muka, dan kuku.
5. **Ubah jadi mesh segi empat**, lalu tempel cakar dan gigi.
6. **Beri tekstur kulit**, lalu bulu.
7. **Pasang tulang.** Belikat dan lengan atas harus dua tulang. Bobot otomatis dulu, lalu betulkan perut, ketiak, dan selangkangan.
8. **Uji regangan sebelum membuat klip.** Taruh di pose paling ekstrem tanpa bulu, dan lihat.
9. **Buat klip dari telapak (*IK*).** Telapak yang menapak dikunci ke tanah, badan yang lewat di atasnya. Kecepatan maju sama dengan panjang langkah dibagi waktunya.
10. **Bandingkan sudut sendi dengan data**, lalu jalankan semua uji di bawah.
11. **Buat versi ringan paling akhir**, dari bentuk dan gerak yang sudah benar.

### Aturan gerak

- **Jalan:** empat ketukan, dua sampai tiga kaki selalu menapak. Badan sedikit turun naik dan bergeser ke sisi kaki yang menahan.
- **Mengaum:** dada dan leher bergerak lebih dulu, rahang menyusul, kepala paling akhir. Semua kaki tetap di tempat.
- **Berdiri:** merunduk dulu, dorong dari paha, tekukan dibagi ke panggul, punggung, dan dada. Jangan semuanya di satu sendi.
- **Titik berat harus jatuh di dalam telapak.** Versi awal hanya 2–4 cm di belakang ujung jari dan terlihat mau jatuh. Sekarang 7–8 cm saat tegak penuh.
- **Dua cakar jangan sama tinggi.** Kalau sama dan terbuka, terlihat melambaikan tangan.

## Membuat versi ringan

![[attachments/hewan/penuh_dan_ringan.jpg]]

| Yang dikurangi | Penuh | Ringan |
| :--- | ---: | ---: |
| Segitiga kulit | 101 ribu | 27 ribu, tetap rapat di muka dan telapak |
| Segitiga bulu | 633 ribu | 66 ribu (16.473 lembar, 4 segitiga per lembar) |
| Tekstur | 2048 | 1024 |
| *Draw call* | 3 | 3 |

- **Bulu lebih sedikit, tetapi lebih lebar.** Lembarnya sekitar dua kali lebih lebar supaya kulit tetap tertutup.
- **Muka paling mudah rusak.** Bulu pendek yang jarang membuat muka belang. Tanpa bulu pendek sama sekali, muka tampak dicukur. Yang berhasil: bulu pendek dilukis di kulit dengan warna setara, lembar bulunya hanya mulai dari pipi dan dahi.
- **Detail yang dulu tertutup bulu jadi terlihat.** Warna bibir yang kebablasan sampai pipi baru ketahuan di versi ringan.

## Uji sebelum dibilang selesai

| Uji | Yang diperiksa | Hasil beruang ringan |
| :--- | :--- | :--- |
| `cek_sendi.py` | sudut sendi terhadap data asli | tabel di atas |
| `cek_regang.py` | kulit yang tertarik di tiap pose | 99,9% rusuk mesh di bawah 2,2 kali saat jalan (dulu 3,9) dan 3,8 kali saat berdiri (dulu 11,2) |
| `cek_jalan.py` | telapak selip, menembus lantai, klip menyambung, titik berat | tidak selip, paling dalam 8 mm di bawah lantai saat berdiri, awal dan akhir klip sama persis |
| `cek_glb.py` | bobot, normal, segitiga kosong | bersih |
| `tools/inspect_glb.py` | PBR, clay, zebra, wireframe | selesai tanpa galat |
| viewer Three.js | tampil dan bergerak di browser | tanpa galat |

Lihat juga render **tanpa bulu**. Perut yang robek tidak terbaca di render berbulu, yang terlihat hanya bulu yang botak.

## Koreksi dari pemilik proyek dan pelajarannya

| Koreksi | Sebabnya | Aturan sekarang |
| :--- | :--- | :--- |
| Beruang pertama "lebih mirip landak" | Jambul bulu runcing, berdiri, dan ujungnya jauh lebih terang. | Bulu rebah, ujung tidak menguncup, warna pangkal dan ujung berdekatan. |
| "Kurang gede atau gagah serem" | Ukurannya benar, tetapi bentuknya rata-rata. Kepala tinggi, kaki kurus. | Ambil acuan jantan besar. Dada seperti tong, kaki tebal, kepala rendah di depan bahu. |
| Gerakan harus tidak aneh | Klip dibuat dari perkiraan mata. | Bandingkan sudut sendi dengan data, ukur regangan kulit. |

Hewan mengikuti aturan yang sama dengan manekin: mata terpejam.

## Yang masih kurang

- **Beruang:** pergelangan depan masih kurang menekuk saat menapak (121 derajat, data 105–108) dan kurang mendorong saat lepas (162, data 200). Lengan atas juga berhenti di 39 derajat, data 22.
- **Beruang:** lipatan paha masih tertarik saat berdiri, di satu titik sampai 6,8 kali. Tertutup bulu, tetapi terlihat tanpa bulu.
- **Beruang:** kaki belakang dan ayunan belikat dibuat dengan perkiraan. Data sudutnya untuk beruang belum ketemu.
- **Kuda:** belikat dan lengan atas masih satu tulang, jadi tidak ada sendi bahu. Itu harus dibetulkan sebelum kudanya dibuat berjalan. Kain dadanya juga tertarik saat kaki diangkat.

## Sumber

- [Shine dkk., 2017, *Journal of Experimental Biology*](https://sites.usc.edu/mcgowanlab/files/2023/02/JEB_Shine_GB_IDA_2017.pdf): sudut sendi kaki depan grizzly.
- [Abstrak SICB](https://sicb.org/?p=22207): telapak depan yang menyerong, dua beruang, hasil awal.
- [Fischer dkk., 2002](https://journals.biologists.com/jeb/article/205/9/1315/8896/Basic-limb-kinematics-of-small-therian-mammals): kaki tiga ruas pada mamalia kecil. Hanya abstraknya yang terbaca.
- [Gerak kuda Tennessee Walking Horse](https://resolve.cambridge.org/core/journals/equine-and-comparative-exercise-physiology/article/twodimensional-kinematics-of-the-flatwalking-tennessee-walking-horse-yearling/2D5F507DA23E3239A4E213E3D2E6A0AC): hanya dari cuplikan pencarian.
- Tabel beda kuda dan beruang di atas, selain telapak depan beruang, memakai pengetahuan anatomi umum dan belum dirujuk satu per satu.
