---
title: Proyek F1 Red Bull RB20
tags:
  - f1
  - rb20
  - blender
  - threejs
created: 2026-12-22
---

# 12 — Proyek F1 Red Bull RB20 (2024, nomor 11)

Model prosedural dari foto peluncuran RB20. Baru sampai **model + GLB + viewer**; reel belum dibuat.

Kembali ke [[Home]] · Aturan sumbu dan pivot: [[09-SOP-Alur-Kerja-dan-Cara-Membuat-dari-Nol]]

![[attachments/rb20_photo_match.png]]

## File

| File | Isi |
| :--- | :--- |
| `models/rb20/make_livery.py` | Tekstur: `livery.png` (6 pita proyeksi samping), `decals.png` (atlas logo), `tyre.png` |
| `models/rb20/build_rb20.py` | Geometri, material, decal, render, ekspor |
| `models/rb20/rb20.glb` | 8,33 MB, 258.062 segitiga, 23 node, tekstur di dalam file |
| `models/rb20/viewer.html` | Viewer Three.js dengan `window.seek(t)` |
| `models/rb20/refs/bull_logo.jpg` | Logo banteng dari user, ditelusuri otomatis jadi livery |

## Perintah

```powershell
python models/rb20/make_livery.py
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b --python models/rb20/build_rb20.py -- --views photo,side
```

Opsi: `--no-export`, `--clay`, `--views none`. `--factory-startup` melewati add-on (mulai ~30 detik lebih cepat).

## Ukuran dan node

- Panjang 5,66 m, lebar 2,00 m, tinggi 1,10 m, jarak roda 3,60 m, `min_z = 0`.
- Ruang kerja skrip `(x, s, z)`: `s` = meter di belakang as depan, `y = 1.8 - s`, hidung `+Y`.
- Bisa dianimasikan: `Wheel_FL/FR/RL/RR` (`rotation.x` negatif = maju), `SteeringWheel`, `DRS_Flap`.

## Pelajaran

1. **Cocokkan kamera dengan foto (PnP).** Sekitar 11 titik yang posisinya diketahui (pusat roda, ujung sayap) cukup untuk menghitung posisi kamera dan lensa. Setelah itu letak logo dihitung balik dari piksel, tidak dikira-kira. View `photo` memakai kamera ini.
2. **Foto samping + jarak roda = penggaris.** 3,6 m dibagi jarak piksel antar as memberi skala; elevasi kamera perlu dikoreksi untuk titik di garis tengah.
3. **Proyeksi samping bocor ke bagian lain.** Airbox, bodi, dan sidepod butuh pita tekstur sendiri, dan permukaan yang menghadap ke atas dipetakan ke warna polos.
4. **Logo di permukaan melengkung:** grid raycast (`decals()`), buang kotak yang kedalamannya melompat supaya tidak menjembatani celah sayap.
5. **AgX membuat livery pucat.** Pakai `Khronos PBR Neutral` di Blender dan `NeutralToneMapping` di Three.js.

## Belum dibuat

- Pembalap dan helm, serat karbon, detail bagian bawah lantai.
- Bagian belakang dibuat tanpa foto belakang RB20, jadi beam wing, diffuser, dan knalpot adalah perkiraan.
- Beberapa sponsor memakai font mirip, bukan logo resmi.
