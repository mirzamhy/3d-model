---
title: Alur Kerja Kendaraan Detail
tags: [kendaraan, model-3d, blender, sop, troubleshooting]
created: 2026-12-25
---
# 24 — Alur Kerja Kendaraan Detail

Cara membuat Honda Vario 160 ABS putih doff versi 3, dari foto sampai GLB, beserta kesalahan yang sempat terjadi. Dipakai sebagai pegangan untuk Scoopy, BeAT, dan NMAX.

Kembali ke [[Home]] · Prinsip bodi: [[18-Playbook-Prompt-dan-Pipeline-v2]] · Foto acuan: [[16-Papan-Referensi]] · Katalog: [[22-Katalog-Model-3D-dan-Manajemen-Proyek]]

![[attachments/kendaraan/vario_v3.jpg]]

## Hasil Vario

- Model: [honda_vario_160_v3.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_vario_160_v3/honda_vario_160_v3.glb), 46,9 MB, 590.975 segitiga, 204 objek.
- Cara membangun ulang dan daftar hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_vario_160_v3/README.md).
- Yang bisa digerakkan: `Steer_Assembly`, `Wheel_F`, `Wheel_R`.
- Versi 1 dan 2 tidak diubah.

### Riwayat Iterasi Vario 160 (v1–v2)

- **Versi 1 (Gate 0–3 *layered quad-cage*):** [honda_vario_160.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_vario_160/honda_vario_160.glb) (`31,9 MB`), dibangun ulang dari *camera solve* 3 foto utama dengan panel *quad-cage* berlapis (`SUBSURF` + `crease_edge` + `SOLIDIFY`) di [models/honda_vario_160/](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_vario_160).
- **Versi 2:** [models/honda_vario_160_v2/](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_vario_160_v2) (bodi dan kokpit diukur ulang sebelum pembaruan dek dalam & saklar di v3).

![[attachments/kendaraan/vario_v1_gate3.jpg]]

![[attachments/kendaraan/vario_v3_detail.jpg]]

## Urutan kerja

1. **Tetapkan tipenya.** Tahun, varian (ABS atau CBS), dan warna harus satu. Foto dari tipe lain merusak ukuran.
2. **Catat ukuran resmi.** Panjang, lebar, tinggi, jarak sumbu roda, tinggi jok, ukuran ban. Angka ini jadi patokan skala.
3. **Kumpulkan foto.** Minimal depan, samping, dan dua sudut serong. Tambah foto pabrik untuk kokpit dan foto suku cadang di marketplace untuk speedometer, saklar, dan grip. Foto cukup dilihat dan ditautkan, tidak disimpan.
4. **Baca titik.** Satu sudut bodi dibaca di sebanyak mungkin foto (`ukur/titik.py`).
5. **Hitung kamera dan titik 3D.** `ukur/hitung.py` mencari letak kamera tiap foto sekaligus letak titiknya (*bundle adjustment*), memakai roda dan jarak sumbu sebagai skala.
6. **Bangun panel dari titik itu.** Tiap panel punya tebal, celah, dan lipatan tegas sendiri. Tidak ada *loft* besar yang dipotong *boolean*.
7. **Bangun bagian mekanis:** roda, rem, mesin, CVT, knalpot, sokbreker.
8. **Bangun kokpit paling akhir dan paling teliti.** Speedometer, saklar, grip, kunci, dan dek dalam paling sering dilihat dari dekat.
9. **Sandingkan dengan foto dari kamera yang sama.** Ulangi sampai bentuknya cocok, bukan hanya letaknya.
10. **Ekspor dan uji.** Lihat daftar di bawah.

## Uji sebelum dibilang selesai

| Uji | Yang diperiksa | Hasil Vario |
| :--- | :--- | :--- |
| `ukur/periksa.py` | lantai Z = 0, poros roda, putaran setang, simetri | roda bebas, beda kiri-kanan paling besar 0,08 mm |
| `ukur/melayang.py` | bagian yang tidak menempel | 14 pulau, semuanya sudah diperiksa |
| `ukur/tembus.py` | sambungan grip dan saklar, lebar setang | 678,8 mm, data resmi 679 mm |
| `tools/inspect_glb.py` | PBR, zebra, clay, wireframe | selesai tanpa galat |

Tiga uji pertama bisa jalan bersamaan karena memakai CPU. Render tetap satu per satu karena memakai GPU.

## Koreksi dari pemilik proyek dan pelajarannya

| Koreksi | Sebabnya | Aturan sekarang |
| :--- | :--- | :--- |
| Dek dalam "masih sama" | Yang diperbaiki roda dan mesin, padahal yang ditunjuk dek dalam. Bentuknya masih rata. | Kerjakan dulu bagian yang ditunjuk. Ukur kedalamannya dari foto serong. |
| Speedometer belum sesuai | Bentuknya diambil dari foto kecil. | Cari foto suku cadang asli memakai kode part. |
| Saklar "masih beda" | Letak tombol cocok, tetapi bentuk rumah, tombol, sayap, spion, dan kabelnya belum. | Bandingkan semua yang terlihat di gambar, termasuk benda di sekitarnya. |

## Jebakan teknis

- **Lebar yang diasumsikan.** Sebuah titik yang hanya terlihat di satu foto butuh lebar anggapan, dan anggapan itu bisa salah beberapa sentimeter. Tandai titik seperti ini sejak awal.
- **Foto pabrik memakai lensa panjang.** Kamera pembanding yang cocok di speedometer bisa meleset di bodi bawah. Cek dengan titik bodi sebelum menggeser model.
- **Ukuran resmi menang.** Lebar setang sempat 702 mm karena hanya mengikuti foto. Setelah dicek ke data resmi, grip dan tuas dipendekkan.
- **Dinding tempelan kelihatan.** Kotak starter baru tampak menyatu setelah dindingnya menjadi bagian dari rumah saklar.
- **Disk penuh.** Render dan inspeksi memakan ruang cepat. Cek sisa disk sebelum render panjang.

## Yang masih kurang di Vario

- Panel putih di bawah setang tampak lebih rendah dan lebih sempit daripada di foto pabrik.
- Panjang 1,886 m, data resmi 1,929 m.
- Dudukan spion lebih sederhana daripada aslinya. Isi laci kiri tidak dimodelkan.

## Hasil Scoopy

![[attachments/kendaraan/scoopy.jpg]]

- Model: [honda_scoopy.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_scoopy/honda_scoopy.glb), 48,6 MB, 744 ribu segitiga, varian Stylish Brown.
- Panjang 1,861 m (resmi 1,869 m), lebar 0,690 m (resmi 0,693 m), tinggi 1,074 m (resmi 1,075 m).
- Lolos uji: tidak ada bagian melayang, ban tidak menabrak apa pun, kiri-kanan simetris.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_scoopy/README.md).

![[attachments/kendaraan/scoopy_detail.jpg]]

### Pelajaran baru dari Scoopy

- **Situs AHM menyimpan foto besar.** Foto samping resmi lebarnya bisa 2.000 sampai 4.000 piksel, jauh lebih tajam daripada galeri dealer.
- **Garis luar dicocokkan, bukan hanya titik.** Lengkung bodi tidak punya sudut untuk ditandai. Garis yang sama di dua foto dipasangkan lewat garis epipolar (`kurva` di `parts/panel.py`).
- **Satu kulit utuh, lalu dipotong.** Kulit bodi dibuat mulus dulu, baru panelnya dipotong mengikuti garis di foto. Pantulan jadi menyambung di celah panel.
- **Foto resmi kadang dicerminkan.** Cek posisi cakram dan knalpot sebelum membaca titik.
- **Uji melayang per kelompok.** Garpu, roda, dan spakbor sempat lolos karena saling menempel, padahal sebagai kelompok tidak tersambung ke bodi. Uji sekarang melihat kelompok, dan diuji balik dengan menggeser satu bagian dengan sengaja.
- **Tabrakan bisa menyamarkan sambungan.** Setelah ban dibebaskan dari pelindung bawah, baru ketahuan poros kemudi belum sampai ke setang.
- **Periksa celah dari sudut rendah.** Latar sempat terlihat tembus di bawah bodi karena spakbor dalam belum ada.

## Hasil BeAT

![[attachments/kendaraan/beat.jpg]]

- Model: [honda_beat.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_beat/honda_beat.glb), 51,0 MB, 894 ribu segitiga, varian Deluxe biru doff.
- Panjang 1,871 m (resmi 1,876 m), lebar tanpa spion 0,669 m (sama dengan resmi), tinggi tanpa spion 1,081 m (resmi 1,080 m).
- Lolos uji: tidak ada kelompok melayang, ban tidak menabrak bodi, setang bebas berputar 38 derajat ke dua sisi, kiri-kanan simetris.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_beat/README.md).

![[attachments/kendaraan/beat_detail.jpg]]

### Pelajaran baru dari BeAT

- **Jarak dan tinggi kamera samping dikunci dengan pasangan kiri-kanan.** Titik yang sama di sisi kiri dan kanan motor (spion, pijakan) menentukan letak kamera. Sebelum itu tinggi kameranya meleset sekitar 15 cm.
- **Foto dekat dikalibrasi lewat titik bersama.** Titik yang sudah diketahui dari foto besar dipakai untuk mencari posisi kamera foto dekat.
- **Cek warna unit di foto.** Varian biru dan unit hitam di galeri dealer beda warna panel. Ambil warna dari foto varian yang sama.
- **Lebar resmi menang atas bacaan foto.** Ujung setang di foto depan mudah meleset karena perspektif.
- **Uji jarak bebas harus padat.** Menguji titik sudut muka saja meloloskan tabrakan di tengah muka yang besar.
- **Hasil render dihitung berkasnya.** Skrip yang diputus batas waktu tetap tampak sukses. Render akhir sekarang satu gambar per proses, lalu berkasnya diperiksa.

## Hasil NMAX Turbo

![[attachments/kendaraan/nmax_turbo.jpg]]

- Model: [yamaha_nmax_turbo.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/yamaha_nmax_turbo/yamaha_nmax_turbo.glb), 47,7 MB, 869 ribu segitiga, varian Turbo Indonesia biru-abu doff dengan pelek perunggu.
- Panjang 1,933 m (resmi 1,935 m), lebar sampai ujung tuas 0,741 m (resmi 0,740 m), tinggi tanpa spion 1,201 m (resmi 1,200 m), tinggi jok 0,766 m (resmi 0,770 m).
- Lolos uji: tidak ada kelompok melayang, ban tidak menabrak bodi, putaran setang 38 derajat ke dua sisi. Poros kemudi dan kabel sengaja menembus tutup dek.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/yamaha_nmax_turbo/README.md).

![[attachments/kendaraan/nmax_turbo_detail.jpg]]

### Pelajaran baru dari NMAX

- **Foto putar 36 sudut paling berguna.** Kamera semua sudut dikalibrasi sekaligus, lalu garis bodi cukup dibaca di satu foto. Kedalamannya dicari dari foto tetangganya (`ukur/lacak.py`).
- **Pasangan foto harus beda sudut cukup lebar.** Dua foto yang hampir searah memberi kedalaman yang meleset jauh.
- **Satu panel, satu permukaan.** Panel yang dijahit dari banyak bidang kecil muncul lipatan palsu. Buntut baru mulus setelah dibuat sebagai satu bidang dengan punggung lembut (`medan` di `parts/tambal.py`).
- **Garis yang berdekatan butuh pasangan titik yang dikunci.** Dua lipatan kowl hanya berjarak 8 mm. Jalanya miring sampai titiknya dipasangkan satu-satu (`tetap`).
- **Pembulatan tepi harus lebih kecil dari jarak jalanya.** Kalau tidak, muncul goresan gelap di lipatan.
- **Penampang jangan terlalu jarang titiknya.** Segitiga yang panjang dan tipis membuat bayangan bergerigi seperti sisir.
- **Perbaikan bisa merusak tempat lain.** Dinding roda yang dilebarkan untuk menutup celah ternyata menembus sayap bawah. Setelah mengubah satu bagian, lihat lagi bagian di sekitarnya dari dekat.

## Motor berikutnya

- [x] Honda Scoopy
- [x] Honda BeAT
- [x] Yamaha NMAX Turbo

Scoopy dan BeAT satu keluarga dengan Vario, tetapi bagian yang dipakai ulang tetap dicocokkan dulu dengan fotonya. NMAX diukur dari awal.

## Hasil Toyota Avanza

![[attachments/kendaraan/avanza.jpg]]

- Model: [toyota_avanza.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/toyota_avanza/toyota_avanza.glb), 22,4 MB, 934 ribu segitiga, tipe 1.5 G CVT abu-abu metalik. Mobil pertama di seri ini.
- Panjang 4,411 m (resmi 4,395 m), lebar tanpa spion 1,733 m (resmi 1,730 m), tinggi 1,700 m, jarak sumbu 2,750 m (keduanya sama dengan data resmi).
- Kabin lengkap: dasbor, speedometer, setir, tuas CVT, panel pintu, tiga baris jok, sabuk, plafon, dan bagasi.
- Pintu, spion, pintu bagasi, setir, dan roda punya poros sendiri. Lolos uji: tidak ada bagian lepas, pintu terbuka 65 derajat dan bagasi 80 derajat tanpa menabrak bodi.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/toyota_avanza/README.md).

![[attachments/kendaraan/avanza_detail.jpg]]

### Pelajaran baru dari Avanza

- **Kabin diukur dari panorama 360 derajat.** Panorama dipecah menjadi enam muka kubus. Titik kameranya satu, jadi arah tiap piksel pasti. Kedalamannya dikunci dari permukaan bodi yang sudah jadi dan foto dasbor lain.
- **Lapisan dalam diturunkan dari bodi luar.** Panel pintu, pilar, dan plafon memakai permukaan luar yang digeser ke dalam. Dengan begitu lapisannya tidak menembus keluar.
- **Buka semua pintu sebelum bilang selesai.** Trim yang menembus ruang roda, engsel yang salah letak, dan bingkai bagasi yang belum ada baru ketahuan setelah pintunya diputar.
- **Engsel di garis kulit luar.** Poros pintu yang terlalu ke dalam membuat tepi pintu menembus spatbor.
- **Zebra untuk sudut membulat.** Garis tepi bumper belakang sudah pas dengan foto, tetapi permukaan di antaranya bergelombang. Titik tengahnya sekarang mengikuti satu permukaan sudut (`_ikut_sudut` di `parts/buntut.py`).
- **Sisi kiri dan kanan tidak selalu cermin.** Tutup bensin hanya ada di kiri. Cek foto kedua sisi.
- **Simpan hasil bangun sekali.** Render dan uji membaca berkas `.blend` yang tersimpan (`b.sh`), jadi tidak perlu membangun ulang satu menit setiap kali.
- **Lihat lagi render besar setelah menambah pengisi celah.** Karet di atas pintu sempat menembus atap dan tidak terbaca oleh uji angka.

## Hasil Mitsubishi Pajero Sport

![[attachments/kendaraan/pajero.jpg]]

- Model: [mitsubishi_pajero_sport.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/mitsubishi_pajero_sport/mitsubishi_pajero_sport.glb), 30,2 MB, 1,38 juta segitiga, tipe Dakar Ultimate 4x4 AT model tahun 2026, putih mutiara.
- Panjang 4,848 m (resmi 4,825 m), lebar tanpa spion 1,815 m (sama), tinggi 1,832 m (resmi 1,835 m), jarak sumbu 2,800 m (sama). Selisih panjang 23 mm belum ketemu sebabnya.
- Kabin hitam dan marun: layar tegak 12,6 inci, speedometer digital, panel AC, setir, tuas transmisi, jok berjahit ketupat, tiga baris, plafon dengan *sunroof*, dan bagasi.
- Pintu, spion, pintu bagasi, setir, dan roda punya poros sendiri. Pintu diuji sampai 65 derajat, bagasi 80 derajat, dan roda depan belok 25 derajat tanpa menabrak bodi.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/mitsubishi_pajero_sport/README.md).

![[attachments/kendaraan/pajero_detail.jpg]]

### Pelajaran baru dari Pajero

- **Batas warna jok harus jatuh di garis jaring.** Kolom dan baris titik ditaruh tepat di batas marun dan hitam. Kalau tidak, tepinya bergerigi.
- **Cari sebab panel yang memutih di bahannya.** Panel AC tampak putih karena gambar pancarannya hanya disambung untuk bahan "Layar" dan "Meter". Mengubah lampu tidak akan menolong. `parts/common.py` di Avanza kemungkinan punya batasan yang sama.
- **Garis terang tajam di jok bisa berasal dari lampu studio.** Bidang lampu area memotong kabin. Lampu titik menghilangkannya.
- **Kaca perlu permukaan sendiri.** Kaca yang mengikuti titik ukur bergelombang 1–3 mm. Satu polinomial per kaca membuat pantulannya mulus.
- **Cek kiri dan kanan setelah dicerminkan.** Kaca spion kiri sempat tidak ada dan tulisan ban kanan terbalik.
- **Permukaan bergelombang: cari dulu titik yang bertentangan.** Di sudut bumper belakang, satu titik lipatan tepi dan dua deret denah saling tarik. Membuang titik itu lebih baik daripada menghaluskan semuanya, yang menggeser tepi sampai 9 mm.
- **Garis yang benar dari samping belum tentu benar dari depan.** Ujung spatbor pas di foto samping, tetapi 3–5 cm terlalu keluar di titik lampu depan sehingga ada celah hitam. Cek setiap ujung panel di minimal dua foto dari arah berbeda.
- **Jalankan uji tabrakan juga dalam keadaan tertutup.** Saku pintu ternyata menembus jok depan, dan itu tidak terlihat di render.
- **Bangun penuh lebih dari 100 detik dijalankan di latar.** Kabin punya bangun sendiri (`kb.sh`) supaya perbaikan jok dan dasbor cepat dicek.

## Hasil Honda Brio

![[attachments/kendaraan/brio.jpg]]

- Model: [honda_brio.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_brio/honda_brio.glb), 24,3 MB, 1,17 juta segitiga, tipe RS CVT *facelift* 2023, Phoenix Orange Pearl dengan atap hitam.
- Panjang 3,810 m (sama dengan data resmi), lebar bodi 1,683 m (resmi 1,680 m), tinggi atap 1,486 m (resmi 1,485 m), jarak sumbu 2,405 m (sama).
- Kabin hitam berjahit jingga: speedometer berbingkai merah dengan MID, layar 7 inci, AC digital, setir, tuas CVT, jok depan bersandaran kepala menyatu, bangku belakang, dan bagasi.
- Pintu, spion, pintu bagasi, setir, dan roda punya poros sendiri. Pintu diuji sampai 65 derajat, bagasi 80 derajat, dan roda depan belok 25 derajat tanpa menabrak bodi.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_brio/README.md).

![[attachments/kendaraan/brio_detail.jpg]]

### Pelajaran baru dari Brio

- **Bangun dibagi tiga dan jalan bersamaan.** Bodi, gril-lampu-roda-kolong, dan kabin dibangun terpisah (`penuh.sh`), lalu digabung (`satu.sh`). Memperbaiki kabin tidak perlu membangun bodi lagi.
- **Kabin dijepit ke dalam kulit bodi.** `parts/jepit.py` mengukur kulit luar yang sudah jadi, lalu menarik masuk titik kabin yang keluar. Sebelumnya ada yang menembus sampai 6–10 cm di pilar dan rel atap.
- **Tanya nama bagiannya, jangan menebak dari gambar.** `ukur/apa.py` menembakkan sinar dari kamera render dan menyebut semua bagian di piksel itu. Lampu mundur yang gelap ternyata tertutup alas merah, bukan soal bahan atau cahaya.
- **Dua foto bisa berselisih di sambungan.** Garis atas dan garis belakang jendela beda 9 mm di titik temunya, jadi tepinya patah. Satu lengkung untuk keduanya menyelesaikannya.
- **Foto samping tidak bisa dipakai untuk permukaan yang hampir sejajar sinarnya.** Bingkai pintu di dekat atap meleset sampai 8 cm. Garisnya sekarang diturunkan dari tepi bukaan jendela.
- **Lihat keluar dari dalam kabin.** Bodi oranye mengintip di ujung pilar A dan pilar C. Celahnya dihitung dari kamera kabin (58 cm² menjadi 0 di pilar A).

## Hasil Honda HR-V

![[attachments/kendaraan/hrv.jpg]]

- Model: [honda_hrv.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_hrv/honda_hrv.glb), 32,6 MB, 1,32 juta segitiga, tipe RS e:HEV *facelift* 2025, Blazing Red Pearl dengan atap hitam.
- Panjang 4,393 m (resmi 4,385 m), lebar bodi 1,789 m (resmi 1,790 m), tinggi dengan antena 1,582 m (resmi 1,590 m), jarak sumbu 2,610 m (sama).
- Kabin hitam berlis merah: meter TFT, layar 8 inci, AC putar tiga kenop, konsol dengan rem parkir elektrik, jok berlubang halus dengan huruf RS timbul, bangku belakang 60:40, dan bagasi.
- Pintu, spion, pintu bagasi, setir, dan roda punya poros sendiri. Pintu diuji sampai 65 derajat, bagasi 80 derajat, dan roda depan belok 20 derajat.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/honda_hrv/README.md).

![[attachments/kendaraan/hrv_detail.jpg]]

### Pelajaran baru dari HR-V

- **Ukur kedalaman dari dua foto yang berseberangan.** Tepi bawah pintu bagasi yang diukur dari dua foto di sisi kiri tidak bisa dipercaya, karena arah pandangnya hampir sama. Foto kiri dan kanan memberi selisih 1–2 mm.
- **Benda di garis tengah mobil bisa diukur dari satu foto.** Letak kiri-kanannya sudah pasti nol. Dua foto sepakat bahwa pelat belakang 57 mm lebih dalam daripada tebakan pertama, jadi ceruknya ikut didalamkan.
- **Titik engsel dicari dengan hitungan.** Skrip mencoba 30 letak engsel per pintu dan menghitung tabrakan di tiga sudut bukaan. Letak perkiraan dari foto menabrak spatbor.
- **Buka pintunya, lalu lihat ke dalam.** Di balik engsel ternyata kosong. Tiang pintu, karet, dan engsel ditambahkan setelah itu.
- **Hitung ulang ukuran akhir terhadap titik foto.** Antena ternyata 14 mm lebih pendek dan baru ketahuan di tabel ukuran.

## Hasil BMW M4 GT3 EVO (mobil balap)

![[attachments/kendaraan/bmw_m4_gt3.jpg]]

- Mobil pertama untuk game balapan. Luarnya detail, kabinnya hanya yang terlihat lewat kaca.
- Versi detail: [bmw_m4_gt3.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/bmw_m4_gt3/bmw_m4_gt3.glb), 8,8 MB, 342.831 segitiga.
- Versi balap: [bmw_m4_gt3_balap.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/bmw_m4_gt3/bmw_m4_gt3_balap.glb), 3,8 MB, 97.881 segitiga, 10 *mesh*.
- Panjang 5,021 m (resmi 5,020 m), jarak sumbu 2,917 m (sama).
- Roda berputar dan belok, kaliper tetap diam. Diuji di Three.js: 12 mobil sekitar 15 ms per gambar, belum termasuk lintasan.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/bmw_m4_gt3/README.md).

![[attachments/kendaraan/bmw_m4_gt3_detail.jpg]]

### Pelajaran baru dari M4 GT3

- **Jangan memangkas kulit bodi.** *Decimate* menggeser garis sambungan, jadi tepi buritan kisut. Kulitnya dibangun ulang dengan jala lebih renggang (`M4_H=.055`) dan hasilnya lebih bersih.
- **Lapisan tipis yang bertumpuk harus dibiarkan utuh.** Pilar B dan kaca samping saling menembus setelah dipangkas. Pemangkasan hanya untuk benda yang berdiri sendiri.
- **Periksa versi ringan di Three.js dari dekat.** Serpihan di jendela tidak terlihat di render Blender dari jauh.
- **Gabungkan per poros.** Dari 274 *mesh* menjadi 10, dan roda tetap bisa digerakkan.

## Hasil Ferrari 296 GT3 (mobil balap)

![[attachments/kendaraan/ferrari_296_gt3.jpg]]

- Mobil balap bermesin tengah. Luarnya detail, kabinnya hanya yang terlihat lewat kaca.
- Versi detail: [ferrari_296_gt3.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/ferrari_296_gt3/ferrari_296_gt3.glb), 8,8 MB, 337.927 segitiga.
- Versi balap: [ferrari_296_gt3_balap.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/ferrari_296_gt3/ferrari_296_gt3_balap.glb), 4,1 MB, 100.204 segitiga, 10 *mesh*.
- Jarak sumbu 2,660 m dan jejak roda 1,726/1,710 m, sama dengan data acuan. Panjang resmi versi GT3 tidak ditemukan.
- Diuji di Three.js: roda berputar dan belok, 12 mobil sekitar 14 ms per gambar, belum termasuk lintasan.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/ferrari_296_gt3/README.md).

![[attachments/kendaraan/ferrari_296_gt3_detail.jpg]]

### Pelajaran baru dari 296 GT3

- **Haluskan sambungan, kunci tepinya.** Dua panel bertemu di bawah lampu dan pantulannya patah. Titik di sekitar sambungan diratakan (`_rata` di `kulit.py`), sedangkan garis tepi hasil ukur tidak bergeser.
- **Lapisan gelap di balik panel harus diperiksa setelah model diringankan.** Kulit yang lebih kasar melengkung ke dalam, lalu lapisan itu menembus ke luar sebagai bercak hitam. Sekarang `ringan.py` memeriksanya dengan sinar dan mendorongnya masuk.
- **Rangka pengaman ikut ukuran atap mobilnya sendiri.** Rangka bekas BMW yang diskala menembus atap 296. Rangka baru dibuat 5 cm di bawah kulit atap.
- **Jangan campur foto dua versi mobil.** Rok dan sirip 296 GT3 Evo berbeda dari versi pertama, jadi foto Evo hanya dipakai untuk garis yang memang sama.

## Hasil Mercedes-AMG GT3 Evo (mobil balap)

![[attachments/kendaraan/mercedes_amg_gt3.jpg]]

- Mobil kedua untuk game balapan, dengan cara kerja yang sama seperti BMW M4 GT3.
- Versi detail: [mercedes_amg_gt3.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/mercedes_amg_gt3/mercedes_amg_gt3.glb), 9,1 MB, 365.698 segitiga.
- Versi balap: [mercedes_amg_gt3_balap.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/mercedes_amg_gt3/mercedes_amg_gt3_balap.glb), 4,5 MB, 115.402 segitiga, 10 *mesh*.
- Panjang 4,745 m (data 4,746 m), lebar bodi 2,048 m (data 2,049 m), tinggi atap 1,240 m (data 1,238 m).
- Jarak sumbu 2,630 m diambil dari AMG GT jalan raya, karena angka untuk GT3 tidak ditemukan.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/mercedes_amg_gt3/README.md).

![[attachments/kendaraan/mercedes_amg_gt3_detail.jpg]]

### Pelajaran baru dari AMG GT3

- **Ukur lebar per bagian, jangan hanya kotak luar.** Kotak luar memuat spion, jadi panel bawah yang menggelembung 40 mm di belakang roda depan tidak ketahuan. Baru terlihat setelah tiap bagian diukur sendiri.
- **Beri titik bantu di antara dua garis tepi.** Garis tepinya benar, tetapi permukaan di antaranya bisa melebar. Titik bantu dihitung dari kedua garis itu.
- **Bercak yang muncul di dua *renderer* bukan pantulan.** Titik putih di atap ternyata rangka kabin yang menembus kulit.
- **Lubang kecil bisa ikut tertutup di versi renggang.** Ventilasi samping hilang karena dianggap celah kecil. Batasnya sekarang mengikuti kerapatan jala.

## Hasil Lamborghini Huracán GT3 EVO2 (mobil balap)

![[attachments/kendaraan/lamborghini_huracan_gt3.jpg]]

- Mobil keempat untuk game balapan. Luarnya detail, kabinnya hanya yang terlihat lewat kaca.
- Versi detail: [lamborghini_huracan_gt3.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/lamborghini_huracan_gt3/lamborghini_huracan_gt3.glb), 8,8 MB, 338.294 segitiga.
- Versi balap: [lamborghini_huracan_gt3_balap.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/lamborghini_huracan_gt3/lamborghini_huracan_gt3_balap.glb), 4,4 MB, 104.295 segitiga, 10 *mesh*.
- Lebar 2,217 m (data 2,221 m), tinggi tanpa antena 1,172 m (data 1,165 m), jarak sumbu 2,648 m (sama dengan data).
- Panjang 4,708 m dengan bibir depan dan sayap, data 4,551 m. Sumbernya tidak menyebut titik ukurnya.
- Diuji di Three.js: roda berputar dan belok, 12 mobil sekitar 12-15 ms per gambar, belum termasuk lintasan.
- Cara membangun ulang dan hal yang belum pasti: [README](file:///C:/Mirza%20Personal/3d-studio-lab/models/lamborghini_huracan_gt3/README.md).

![[attachments/kendaraan/lamborghini_huracan_gt3_detail.jpg]]

### Pelajaran baru dari Huracán GT3

- **Periksa GLB akhir, bukan hanya model kerjanya.** Segitiga gelap di rangka putih dan bentuk hitam di atas lampu belakang hanya muncul di versi balap. `ukur/cek_glb.py` membaca berkas akhirnya langsung, tetapi yang di ekor baru ketahuan lewat gambar dekat dari kamera yang sama.
- **Lapisan gelap tidak perlu ada di semua tempat.** Di ekor ia terlihat lewat ceruk lampu, jadi dibuang mulai dari belakang roda.
- **Menurunkan atap berarti memeriksa rangka pengaman lagi.** Atap diturunkan agar cocok dengan foto, lalu rangkanya menembus kulit.
- **Dudukan yang memegang bilah tipis harus berhenti di dalam bilahnya.** Sudut dudukan sayap menembus sisi bawah dan memotong tulisan.

## Mobil berikutnya

- [x] Toyota Avanza
- [x] Mitsubishi Pajero Sport
- [x] Honda Brio
- [x] Honda HR-V
- [x] BMW M4 GT3 EVO (balap)
- [x] Mercedes-AMG GT3 Evo (balap)
- [x] Ferrari 296 GT3 (balap)
- [x] Lamborghini Huracán GT3 EVO2 (balap)
