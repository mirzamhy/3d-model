---
title: Film Dokumenter Dan Cooper
tags: [video, blender, dokumenter, dan-cooper]
created: 2026-12-24
---

# Film Dokumenter Dan Cooper

Film 65 detik tentang pembajakan pesawat 24 November 1971. Cara berceritanya belajar dari [[14-Riset-Gaya-Sisi-Lain]], tetapi dunia visual, naskah, dan asetnya buatan sendiri.

- Format: 1920×1080, 30 fps, 1.950 frame, 11 *shot*, Blender EEVEE
- Berkas: [folder proyek](file:///C:/Mirza%20Personal/3d-studio-lab/dan-cooper/)
- Warna merah-oranye untuk tokohnya hanya dipakai Cooper, supaya mata langsung menemukannya

## Berkas yang dipakai

| Berkas | Isi |
|---|---|
| `blender/film_v2.py`, `shots_v2.py` | Adegan versi sekarang (`film.py`, `shots.py` = versi lama) |
| `blender/props.py` | Dasi, koper, parasut punggung, parasut dada |
| `blender/props_check.py` | Melihat satu benda dari 5 sisi |
| `blender/render_all.sh s3 s4` | Render adegan tertentu; frame yang sudah ada dilewati |
| `blender/compose.py` | Teks, judul, suara → `dan_cooper_1menit.mp4` |
| `make_audio_long.py` | Campuran suara dan narasi |

Setelah mengubah adegan, pindahkan dulu frame lamanya dari `blender/frames/`. Kalau tidak, frame itu dilewati saat render ulang.

## Pelajaran

1. **Referensi dulu, baru model.** Dasi, koper, dan parasut versi pertama salah karena dibuat dari ingatan. Kumpulkan foto dari beberapa sisi, lalu cek modelnya dari 5 sisi.
2. **Pikirkan cara benda dipakai.** Koper dibuka oleh pemiliknya: kunci di sisi dia, engsel di sisi lutut. Akibatnya isi koper hanya terlihat dari samping atau belakang tutup, jadi posisi kameranya ikut berubah.
3. **Render satu adegan pada satu waktu.** Dengan RAM 14 GB, dua Blender sekaligus malah lebih lambat.
4. **Periksa tepi latar di frame pertama dan terakhir tiap *shot*.** Di adegan pantai, ujung deretan hutan sempat terlihat karena kamera awalnya menengok lebih ke kanan.
5. **Tangan polos tanpa jari** adalah gaya tokohnya, bukan kesalahan.
