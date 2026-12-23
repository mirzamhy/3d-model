---
title: The Final Lap — duel lap terakhir Abu Dhabi 2021
tags: [f1, threejs, blender, reel]
created: 2026-12-22
---
# 13 — The Final Lap (reel 36 detik, 1080×1920, 30 fps)

Film pendek orisinal tentang duel #33 vs #44 di lap terakhir Abu Dhabi, 12 Desember 2021. Fakta balapan dipakai (ban, Turn 5, serangan balik, finis). Mobil, cat, sirkuit, papan iklan, sudut kamera, musik, dan suara mesin dibuat sendiri. Tidak ada logo, potongan siaran, atau komentar asli.

Kembali ke [[Home]] · SOP: [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]] · Toolkit mesh: [[12-Proyek-F1-Red-Bull-RB20]]

## Berkas (`final-lap/`)
- `car/make_textures.py` → cat, nomor, ban. `car/build_car.py` → `car.glb` (satu geometri untuk dua mobil, tekstur ditukar di Three.js). Skrip ini meminjam fungsi mesh dari `models/rb20/build_rb20.py`, jadi file itu jangan dihapus.
- `world.js` sirkuit (`track(s, lat)` = posisi dari jarak tempuh dan geser samping, `lat > 0` = kiri), `scene.js` 14 shot + partikel + post, `make_audio.py` musik dan mesin.
- `render_all.sh` render 3 bagian paralel lalu gabung audio. `sheet.sh out.jpg 1.2,16,21` = contact sheet cepat.

## Pelajaran
- `Page.captureScreenshot` makan ±1,6 detik per frame, padahal GPU cuma ±54 ms. Gambar caption ke canvas 2D lalu `toDataURL` → 0,26 detik per frame.
- Motion blur = rata-rata 9–12 sub-frame di target HalfFloat. Slow motion pakai shutter lebih pendek supaya tidak berbayang.
- Partikel dihitung murni dari waktu, jadi frame bisa dirender paralel dan hasilnya sama.
- Potongan shot jatuh di ketukan 120 BPM (kelipatan 0,5 detik).

## Mobil 44 versi detail (`final-lap/car44/`, 22 Desember 2026)
- CENDOL GP 44, desain dan nama tim orisinal (hitam, perak, hijau). Bukan tiruan livery tim asli.
- `make_textures.py` → cat, karbon, ban, helm, layar setir. `build_car44.py` → `cendol44.glb` + render studio. `bash run.sh hero,side 32 --no-export` = render cepat. `viewer.html` = viewer Three.js.
- `build_car44.py` meminjam kode dari `car/build_car.py` dan `models/rb20/build_rb20.py`, jadi dua file itu jangan dihapus.
- Roda, setir, dan `DRS_Flap` adalah node terpisah.
- Belum dipasang ke film. `final_lap.mp4` masih memakai livery lama.
