---
title: Papan Referensi
tags: [referensi, moc]
created: 2026-12-23
---
# 16 — Papan Referensi

Tempat semua foto acuan. Satu catatan untuk satu model, plus satu catatan untuk contoh gaya.

Kembali ke [[Home]] · Katalog model 3D: [[22-Katalog-Model-3D-dan-Manajemen-Proyek]] · Pilihan gaya: [[15-Galeri-Gaya-3D]] · Bedah 5 video: [[17-Bedah-5-Video-Referensi-3D-AI]] · Playbook v2: [[18-Playbook-Prompt-dan-Pipeline-v2]]

## Isi papan

| Catatan | Status | Yang paling dibutuhkan |
| :--- | :--- | :--- |
| [[Ref-Skyline-R34]] | Belum ada foto | Samping, depan, 3/4 depan |
| [[Ref-B737-800-Garuda]] | 1 foto | Depan dekat, hidung, mesin |
| [[Ref-F1-Abu-Dhabi-2021]] | Belum ada foto | Samping RB16B dan W12 |
| [[Ref-WALL-E]] | Belum ada foto | Depan, samping, mata |
| [[Ref-Kota]] | 91 objek, foto di luar vault | Objek yang fotonya masih di bawah 10 |
| [[Ref-UNAIR-Kampus-C]] | Dossier OSM, blueprint & satelit di luar vault | Foto fasad gedung fakultas tersisa |
| [[Ref-Gaya]] | Kosong | Contoh gaya yang kamu suka |

Foto Bandara Juanda sudah ada di luar vault: `juanda-airport/references/photos` dan `photos_v2` (28 foto, sumbernya di `credits.json`).

## Cara menambah referensi

1. Buka catatan modelnya, lalu tempel gambar (`Ctrl+V`) atau seret ke tabel. Obsidian menyimpannya di `attachments/`.
2. Isi sumber dan lisensinya. Tanpa sumber, gambar hanya untuk dilihat, jangan dipakai jadi tekstur.
3. Model baru: buat catatan di `referensi/`, lalu jalankan perintah **Insert template** dan pilih [[Template-Referensi]].

## Foto yang bagus untuk acuan

- Lensa panjang dan diambil dari jauh, supaya bentuk tidak melengkung.
- Tahun dan varian sama persis dengan model yang dibuat.
- Ada ukuran yang diketahui, misalnya jarak antar roda.
- Minimal samping, depan, belakang, atas, dan 3/4.

## Syarat sebelum masuk tahap livery

- [ ] Garis luar dari samping menempel dengan foto.
- [ ] Garis luar dari depan menempel dengan foto.
- [ ] Render clay dari sudut 3/4 dikenali tanpa cat dan logo.
- [ ] Render `zebra` (`tools/inspect_glb.py --zebra`) mulus tanpa pinch/patah kurva sebelum panel dipotong.
- [ ] Celah panel fisik ber-bevel terlihat dari jarak kamera di video.
- [ ] Ventilasi/louver/grille tembus pandang ke rongga komponen dalam (bukan stiker hitam solid).
