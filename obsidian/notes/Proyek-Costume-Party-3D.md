---
title: Proyek Costume Party 3D
tags:
  - proyek
  - game
  - chibi
  - threejs
created: 2026-12-31
---

# Proyek Costume Party 3D

Kembali ke [[Home]]

Boardgame `D:\costume-party` dibuat ulang dalam 3D di `C:\Mirza Personal\costume-party-3d`. Dibangun dengan `kit.py` dari [[23-Aset-Kota-dan-Miniatur]] (disalin, aslinya tidak diubah). Karakter mengikuti aturan lab: tanpa mata dan alis.

## Aset
- `blender/karakter.py` → `karakter.glb`: 20 chibi, 318 ribu segitiga, 6,5 MB. Tinggi sekitar 1 satuan, alas di z = 0.
- `blender/papan.py` → `papan.glb`: 5 ruang, meja, baki dadu, 100 ribu segitiga, 4,7 MB. `papan.json` memuat bentuk ruang dan daerah yang tertutup perabot, supaya pion tidak berdiri di dalam meja.

## Pelajaran
- Depan di Blender (+Y) menjadi −Z di Three.js. Figur diputar 180° supaya menghadap kamera.
- Urutan node di GLB menjadi alfabetis. Cari tokoh lewat nama, jangan lewat nomor.
- Winding `mesh` dan `kisi` diuji terhadap pusat kepala, bukan titik nol. Kaca helm astronot dan masker dokter sempat tidak terlihat karena ini.
- Hasil dadu dibaca dari sisi yang menghadap atas setelah berhenti, bukan ditentukan lebih dulu. Dari 3.000 lemparan, tiap sisi muncul 488–518 kali.
- Bayangan hanya dihitung ulang saat ada benda bergerak.
- `requestAnimationFrame` di panel browser bisa sangat jarang. Ukur waktu gambar dengan `readPixels`, jangan dari fps panel.
- Potret kartu dirender dari GLB saat game dimuat, jadi tidak ada gambar terpisah yang harus disamakan.

## Tamu yang hidup (idle)
- `karakter.py` menandai tiap potongan geometri: alas, badan, kepala, tangan kiri, tangan kanan. Barang yang dipegang ikut tangannya. Tanpa tanda, potongan di atas leher dianggap kepala.
- `js/rangka.js` menggabungkan bagian menjadi SkinnedMesh per bahan dengan 5 tulang bergerak, jadi jumlah panggilan gambar tidak bertambah.
- `js/hidup.js` berisi tingkahnya: ngobrol berdua, memakai perabot, jalan-jalan, joget, dan satu gerakan khas per tokoh.
- Tamu berjalan lewat titik kosong di ruangnya sendiri dan memesan titik berikutnya sebelum melangkah. Pemesanan titik saja tidak cukup: dua tamu yang bersilangan masih bersenggolan (jarak 0,34). Garis langkah keduanya harus dibandingkan juga; setelah itu jarak minimumnya 0,556 dalam simulasi 20 menit.
- Peluang tingkah sama untuk semua tokoh, supaya tidak membocorkan siapa pemainnya.

## Kocokan dadu
- Gelas kulit dibuat langsung di `js/dunia.js`. Urutannya: dadu masuk gelas, dikocok sekitar 2 detik (atau selama tombol ditahan), dituang, lalu fisika mengambil alih.
- Bagian kocok hanya animasi. Hasil tetap ditentukan fisika setelah dadu keluar dari gelas.
- Supaya bergulir lebih lama: gravitasi 26 → 19, pantulan .38 → .5, dan sudut dadu lebih bulat. Median guliran 1,2 → 1,8 detik.
