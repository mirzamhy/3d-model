---
title: Aset Kota dan Miniatur
tags: [kota, model-3d, aset, threejs, blender]
created: 2026-12-24
---
# 23 — Aset Kota dan Miniatur

101 objek kota Indonesia, masing-masing dalam tiga tingkat bentuk, plus empat miniatur yang bisa dijelajahi. Semuanya dibuat dengan skrip.

Kembali ke [[Home]] · Foto acuan: [[Ref-Kota]] · Video dan miniatur: [[Proyek-kota-miniatur]] · Katalog: [[22-Katalog-Model-3D-dan-Manajemen-Proyek]]

![[attachments/kota/miniatur_kota.jpg]]

## Tiga tingkat bentuk

| Tingkat | Isinya | Rata-rata segitiga | Dipakai untuk |
| :--- | :--- | ---: | :--- |
| Sederhana | siluet dan massa bersih, warna dan roda terbaca | 2.500 | latar jauh, game, denah |
| Semi | maket: kaca gelap, lampu, celah besar | 12.200 | jarak menengah, penjelajah di peramban |
| Detail | interior terlihat, celah panel, bagian mekanis, tekstur PBR | 35.700 | jarak dekat, render akhir |

Tiap gambar di bawah berurutan: sederhana, semi, detail.

### Gedung (21)
![[attachments/kota/aset_gedung.jpg]]
### Kendaraan (21)
![[attachments/kota/aset_kendaraan.jpg]]
### Rumah (5)
![[attachments/kota/aset_rumah.jpg]]
### Jalan (13)
![[attachments/kota/aset_jalan.jpg]]
### Perabot jalan (12)
![[attachments/kota/aset_perabot.jpg]]
### Pelabuhan (13)
![[attachments/kota/aset_pelabuhan.jpg]]
### Alam dan desa (13)
![[attachments/kota/aset_alam.jpg]]
### Orang (3 berkas)
![[attachments/kota/aset_orang.jpg]]

Figur orang dibuat tanpa mata. Ukuran tubuhnya dari data antropometri, dan struktur laki-laki berbeda dari perempuan.

## Tempat berkas
- Model: [glb_v2](file:///C:/Mirza%20Personal/3d-studio-lab/models/kota/glb_v2) (303 GLB). Versi lama yang dibekukan: [glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/kota/glb). Kedua gaya masjid disimpan: yang lama di `glb`, yang baru di `glb_v2`.
- Aturan, simpul gerak, dan log evaluasi: [CATATAN-KERJA.md](file:///C:/Mirza%20Personal/3d-studio-lab/models/kota/CATATAN-KERJA.md)

Membangun ulang satu objek:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python models\kota\bangun.py -- ruko --tingkat 0,1,2 --out glb_v2
```

## Fungsi yang diuji
Uji gerak membaca GLB hasil ekspor, bukan skrip pembuatnya. Hasil 24 Desember 2026: **586 dari 586 lulus** di tiga tingkat.

| Kelompok | Yang diukur |
| :--- | :--- |
| Mobil, bus, truk | roda tidak selip, roda menyentuh jalan, geometri Ackermann, jari-jari putar, ban tidak menembus badan saat setir penuh, sudut gandengan |
| Motor, sepeda, becak | sudut rebah di tikungan, pedal tetap mendatar, jarak tempuh per putaran engkol |
| Kereta | roda tidak selip, bogie mengikuti rel di tikungan 160 m |
| Kapal | kedalaman sarat, stabilitas (GM), periode oleng, gerak di gelombang, miring saat belok |
| Derek, forklift | ayunan beban, tali selalu sampai ke spreader, boom terangkat, garpu naik |
| Orang | kaki tidak menembus tanah atau terseret, tangan tetap di setang |
| Lain-lain | pintu dan gerbang, palang kereta, urutan lampu lalu lintas, lampu mercusuar, katrol sumur |

## Pelajaran yang bisa dipakai lagi
1. **Satu bug di alat bersama menyebar ke mana-mana.** Dari 700 muka terbalik, 654 berasal dari satu fungsi cermin.
2. **Gambar kecil menyembunyikan cacat.** Jendela gedung sederhana berkedip karena celahnya hanya 2 cm. Baru terlihat setelah gambarnya dipotong rapat. Sekarang 5 cm, dan 14 cm untuk menara setback.
3. **Celah pelat mengikuti jarak pandang,** bukan ukuran benda. Gedung dilihat dari ratusan meter, jadi celahnya harus lebih besar daripada celah pada mobil.
4. **Uji tata letak dengan angka.** Tabrakan, roda tenggelam, dan pohon di jalan ditemukan skrip sebelum terlihat di video.
5. **Pola berulang mudah terbaca palsu.** Sawah tampak seperti papan catur sampai tiap teras diberi satu musim tanam.
6. **Jangan ada dua penulis di satu folder.** Kalau dua sesi mengubah pustaka yang sama bersamaan, model bisa gagal dibangun di tengah jalan.

## Yang belum pasti
Beberapa ukuran masih dari ingatan, antara lain ukuran kapal dan lajunya, jarak bogie KRL, bentang RTG, dan tinggi JPO. Daftar lengkapnya ada di CATATAN-KERJA. Cek dulu sebelum dipakai untuk pekerjaan yang butuh ukuran akurat.
