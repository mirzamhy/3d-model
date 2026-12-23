---
title: Galeri Gaya 3D
tags: [gaya, referensi, threejs, blender]
created: 2026-12-23
---
# 15 — Galeri Gaya 3D

Empat belas gaya pada dua model yang sama, dari sudut kamera yang sama. Bedanya murni dari gaya. Semua gambar dirender dari model di studio ini, bukan diambil dari internet.

Kembali ke [[Home]] · Tempat menaruh contoh dari luar: [[16-Papan-Referensi]] dan [[Ref-Gaya]]

![[ringkasan_walle.jpg]]

Urutan: realistis, sinematik malam, diorama miniatur, kartun, komik, clay pastel, plastisin, low-poly, voxel, pixel retro, cat air, sketsa pensil, blueprint, hologram.

## Pilih cepat

| Kebutuhan | Gaya |
| :--- | :--- |
| Mobil atau pesawat terlihat mahal | [[#Realistis (PBR studio)\|Realistis]], [[#Sinematik malam\|Sinematik]] |
| Dokumenter dan sejarah | [[#Diorama miniatur\|Diorama]], [[#Cat air\|Cat air]] |
| Karakter dan cerita ringan | [[#Kartun (cel shading)\|Kartun]], [[#Plastisin (stop motion)\|Plastisin]] |
| Menjelaskan cara kerja | [[#Blueprint\|Blueprint]], [[#Hologram\|Hologram]], [[#Sketsa pensil\|Pensil]] |
| Gaya game | [[#Low-poly\|Low-poly]], [[#Voxel (balok)\|Voxel]], [[#Pixel retro\|Pixel retro]] |
| Transisi di reel | Clay pastel → realistis, pensil → realistis, hologram → realistis |

## Daftar gaya

### Realistis (PBR studio)

| WALL-E | Skyline |
| :---: | :---: |
| ![[realistis_walle.jpg\|320]] | ![[realistis_skyline.jpg\|320]] |

- **Ciri:** Bahan meniru benda asli: logam memantul, karat kasar, bayangan lembut.
- **Cocok untuk:** Mobil, pesawat, produk, adegan sesudah *beat drop*.
- **Cara membuat:** `MeshStandardMaterial` + environment map + satu lampu utama. Di Blender: Principled BSDF, cahaya area besar.
- **Hindari:** Kilap yang rata di semua bagian. Beri variasi kekasaran, bayangan celah (AO), dan tepi membulat.
- **Referensi:** [N8AO](https://github.com/N8python/n8ao), [three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer), [Infinigen](https://github.com/princeton-vl/infinigen)

### Sinematik malam

| WALL-E | Skyline |
| :---: | :---: |
| ![[sinematik_walle.jpg\|320]] | ![[sinematik_skyline.jpg\|320]] |

- **Ciri:** Gelap, siluet kuat, dua cahaya tepi berbeda warna (oranye dan biru).
- **Cocok untuk:** Pembuka dramatis, teaser, cerita misteri seperti Dan Cooper.
- **Cara membuat:** Cahaya sekitar hampir nol, dua `SpotLight` dari belakang, vignette. Tambah kabut tipis di adegan penuh.
- **Hindari:** Semua terang. Sisakan bagian hitam supaya mata tahu harus melihat ke mana.
- **Referensi:** [[14-Riset-Gaya-Sisi-Lain]]

### Diorama miniatur

| WALL-E | Skyline |
| :---: | :---: |
| ![[diorama_walle.jpg\|320]] | ![[diorama_skyline.jpg\|320]] |

- **Ciri:** Seperti maket di meja: fokus sempit, warna hangat, benda kecil di sekitar.
- **Cocok untuk:** Dokumenter, kota, bandara, peta kejadian.
- **Cara membuat:** Kabur di atas dan bawah gambar (*tilt-shift*), cahaya matahari rendah, saturasi dinaikkan. Di Blender: DOF kamera dengan f-stop kecil.
- **Hindari:** Kabur mengenai objek utama.
- **Referensi:** [[14-Riset-Gaya-Sisi-Lain]]

### Kartun (cel shading)

| WALL-E | Skyline |
| :---: | :---: |
| ![[kartun_walle.jpg\|320]] | ![[kartun_skyline.jpg\|320]] |

- **Ciri:** Warna rata 2–3 tingkat dan garis tepi gelap.
- **Cocok untuk:** Karakter, video lucu, penjelasan untuk umum.
- **Cara membuat:** `MeshToonMaterial` + `gradientMap` 3 tingkat + garis dari beda kedalaman dan arah permukaan. Di Blender: Shader to RGB + Color Ramp.
- **Hindari:** Hanya mengganti shader. Bentuknya juga perlu dilebihkan: kepala lebih besar, detail lebih sedikit.
- **Referensi:** [OutlineEffect](https://threejs.org/docs/pages/OutlineEffect.html), [Malt](https://github.com/bnpr/Malt), [Blender NPR Port](https://github.com/bb-yi/blender), [Geometry in Style](https://arxiv.org/abs/2503.23241)

### Komik (halftone)

| WALL-E | Skyline |
| :---: | :---: |
| ![[komik_walle.jpg\|320]] | ![[komik_skyline.jpg\|320]] |

- **Ciri:** Titik cetak di area gelap, garis tebal, latar satu warna.
- **Cocok untuk:** Judul, momen aksi, thumbnail.
- **Cara membuat:** Dua tingkat cahaya + pola titik miring yang membesar di bayangan.
- **Hindari:** Titik terlalu kecil. Di layar HP polanya bisa hilang atau berkedip.
- **Referensi:** [postprocessing](https://github.com/pmndrs/postprocessing)

### Clay pastel (viewport)

| WALL-E | Skyline |
| :---: | :---: |
| ![[clay-pastel_walle.jpg\|320]] | ![[clay-pastel_skyline.jpg\|320]] |

- **Ciri:** Tiap bagian satu warna pastel polos tanpa tekstur.
- **Cocok untuk:** Pembuka reel sebelum berubah ke versi nyata; mengecek bentuk.
- **Cara membuat:** Satu `MeshStandardMaterial` kasar per bagian. Sudah dipakai di Skyline, Juanda, dan Final Lap.
- **Hindari:** Terlalu lama di layar. Gaya ini juga membuka semua cacat bentuk.
- **Referensi:** [[10-Bedah-Recreate-Video-Contoh-Skyline-R34]]

### Plastisin (stop motion)

| WALL-E | Skyline |
| :---: | :---: |
| ![[plastisin_walle.jpg\|320]] | ![[plastisin_skyline.jpg\|320]] |

- **Ciri:** Tersusun dari gumpalan per warna, tepi membulat, ada bekas tekanan dan sidik jari.
- **Cocok untuk:** Cerita hangat, karakter, konten anak.
- **Cara membuat:** Pisahkan model per warna, tebalkan tiap bagian sampai tepinya bulat, lalu tumpuk. Pakai warna polos, bukan tekstur asli. Di Blender: Remesh Voxel per bagian + Smooth + noise pada Bump. Animasikan 12 gambar per detik.
- **Hindari:** Mencampur warna antar bagian; hasilnya kabur dan keruh. Detail kecil seperti tulisan perlu dibuat lebih tipis dan diangkat ke depan.
- **Referensi:** [Kin Klei](https://kinpraw.gumroad.com/l/kinklei) (gratis, untuk Cycles)

### Low-poly

| WALL-E | Skyline |
| :---: | :---: |
| ![[low-poly_walle.jpg\|320]] | ![[low-poly_skyline.jpg\|320]] |

- **Ciri:** Bidang datar besar, satu warna per bidang.
- **Cocok untuk:** Game, peta, latar yang ringan.
- **Cara membuat:** Contoh ini dibuat otomatis dengan menggabungkan titik. Untuk hasil bagus, bangun manual dengan sedikit bidang dan `flatShading`.
- **Hindari:** Mengandalkan penyederhanaan otomatis. Jari WALL-E dan garis cat Skyline di contoh ini jadi pecah.
- **Referensi:** [WAM](https://github.com/elliottdehn/wam), [Robust Low-Poly Meshing](https://robust-low-poly-meshing.github.io/)

### Voxel (balok)

| WALL-E | Skyline |
| :---: | :---: |
| ![[voxel_walle.jpg\|320]] | ![[voxel_skyline.jpg\|320]] |

- **Ciri:** Semua tersusun dari kubus kecil.
- **Cocok untuk:** Gaya mainan atau game balok, transisi benda terbentuk atau hancur.
- **Cara membuat:** Ambil titik di permukaan terluar, bulatkan ke kisi, lalu beri satu warna palet per kubus dari suara terbanyak. Gambar dengan `InstancedMesh`, tambahkan tepi kubus membulat, bayangan celah (AO), dan alas.
- **Hindari:** Merata-ratakan warna tekstur; kubusnya jadi belang. Kubus juga jangan terlalu besar: contoh ini memakai 3,4 cm untuk WALL-E dan 6,2 cm untuk Skyline.
- **Referensi:** [Cubic Stylization](https://github.com/HTDerekLiu/CubicStylization_Cpp) (serupa, tapi bentuknya tetap menyatu)

### Pixel retro

| WALL-E | Skyline |
| :---: | :---: |
| ![[pixel-retro_walle.jpg\|320]] | ![[pixel-retro_skyline.jpg\|320]] |

- **Ciri:** Resolusi rendah, warna terbatas, pola titik antar warna.
- **Cocok untuk:** Nostalgia game, layar judul, intro singkat.
- **Cara membuat:** Gambar 150×150 piksel, warna dibulatkan, *dither* Bayer 4×4, lalu diperbesar tanpa penghalusan.
- **Hindari:** Kamera bergerak halus. Kunci gerakan ke kisi piksel supaya tidak berkedip.
- **Referensi:** [postprocessing](https://github.com/pmndrs/postprocessing) (efek Pixelation)

### Cat air

| WALL-E | Skyline |
| :---: | :---: |
| ![[cat-air_walle.jpg\|320]] | ![[cat-air_skyline.jpg\|320]] |

- **Ciri:** Warna menyatu dalam bercak, tekstur kertas, tepi sedikit goyah.
- **Cocok untuk:** Cerita sejarah, suasana tenang, latar pemandangan.
- **Cara membuat:** Filter Kuwahara + butiran kertas + garis tipis.
- **Hindari:** Pola kertas ikut bergerak bersama objek. Pola harus diam di layar.
- **Referensi:** [Survei stroke rendering](https://github.com/ndrwmlnk/stroke-rendering)

### Sketsa pensil

| WALL-E | Skyline |
| :---: | :---: |
| ![[pensil_walle.jpg\|320]] | ![[pensil_skyline.jpg\|320]] |

- **Ciri:** Garis tepi dan arsiran di atas kertas.
- **Cocok untuk:** Proses desain, transisi dari sketsa ke jadi, penjelasan.
- **Cara membuat:** Garis dari kedalaman dan arah permukaan, arsiran dari terang-gelap.
- **Hindari:** Arsiran di semua tempat. Biarkan bagian terang kosong.
- **Referensi:** [Neural Strokes](https://github.com/DifanLiu/NeuralStrokes), Line Art bawaan Blender

### Blueprint

| WALL-E | Skyline |
| :---: | :---: |
| ![[blueprint_walle.jpg\|320]] | ![[blueprint_skyline.jpg\|320]] |

- **Ciri:** Garis putih di kertas biru berkotak.
- **Cocok untuk:** Menjelaskan ukuran, fakta teknis, pembuka proyek.
- **Cara membuat:** Hanya garis tepi, tanpa cahaya. Tambahkan garis ukuran dan label.
- **Hindari:** Garis terlalu rapat. Sembunyikan bagian kecil seperti jaring gril.
- **Referensi:** [[04-Proyek-Bandara-Juanda-3D-Assets]]

### Hologram

| WALL-E | Skyline |
| :---: | :---: |
| ![[hologram_walle.jpg\|320]] | ![[hologram_skyline.jpg\|320]] |

- **Ciri:** Tembus pandang, tepi menyala, garis pemindai.
- **Cocok untuk:** Teknologi, membedah isi mesin, transisi pindai.
- **Cara membuat:** Shader *fresnel* dengan pencampuran aditif + garis horizontal.
- **Hindari:** Isi model berantakan. Semua bagian dalam akan terlihat.
- **Referensi:** [THREE-CustomShaderMaterial](https://github.com/FarazzShaikh/THREE-CustomShaderMaterial)

## Render ulang atau tambah gaya

```powershell
node tools/galeri-gaya/render.mjs
```

Sebagian saja: `--model=walle --gaya=kartun,voxel`. Gaya diatur di `STYLES` dalam `tools/galeri-gaya/scene.js`, model di `MODELS`. Gambar masuk ke `attachments/gaya/`. Gambar ringkasan di atas tidak ikut diperbarui.

Contoh ini untuk memilih arah, bukan hasil akhir. Bentuk Skyline sendiri masih perlu diperbaiki, lihat [[Ref-Skyline-R34]].
