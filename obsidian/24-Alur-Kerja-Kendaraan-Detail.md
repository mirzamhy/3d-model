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

## Motor berikutnya

- [x] Honda Scoopy
- [x] Honda BeAT
- [ ] Yamaha NMAX Turbo (*WIP*: kalibrasi 36 sudut & kulit awal sudah dimulai, status lanjutan di [CATATAN-LANJUT.md](file:///C:/Mirza%20Personal/3d-studio-lab/models/yamaha_nmax_turbo/CATATAN-LANJUT.md))

Scoopy dan BeAT satu keluarga dengan Vario, tetapi bagian yang dipakai ulang tetap dicocokkan dulu dengan fotonya. NMAX diukur dari awal.
