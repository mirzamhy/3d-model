---
title: Pelajaran Teknis & Troubleshooting Playbook
tags:
  - troubleshooting
  - lesson
  - pipeline
  - threejs
  - blender
created: 2026-12-22
---

# 07 — Pelajaran Teknis & Troubleshooting Playbook

Kumpulan **13 masalah nyata & solusi teruji** yang ditemui selama pengerjaan proyek Skyline R34 dan Bandara Juanda v1→v3.

Kembali ke [[Home]] · Lihat [[01-Arsitektur-Pipeline-3D-Video]].

---

> [!WARNING] 1. Jangan Pernah Pakai `requestAnimationFrame` / `THREE.Clock` untuk Render Video
> Frame rate headless Chrome naik-turun. Bila animasi memakai `getDelta()` atau `Clock`, kecepatan mobil, roda, dan pesawat akan tidak sinkron dengan audio.
> **Solusi:** ekspos `window.seek(t)` yang deterministik dan hitung seluruh posisi/rotasi langsung dari `t = frame / 30`.

> [!WARNING] 2. `THREE.TextureLoader` Wajib `flipY = false` untuk Tekstur glTF
> Saat mengganti `material.map` pada kloning `.glb` (contoh: livery 2K **Lion Air & Citilink** di `b737_garuda.glb`), default `TextureLoader` memakai `flipY = true` sehingga tekstur **terbalik atas-bawah**.
> **Solusi:** selalu set `tex.flipY = false`, `tex.colorSpace = THREE.SRGBColorSpace`, dan **clone material terlebih dahulu** (`o.material = o.material.clone()`) agar aset hero Garuda tidak ikut berubah.

> [!WARNING] 3. Set `anisotropy = 16` Secara Manual pada Material `.GLB`
> Memberi `anisotropy` hanya pada tekstur jalan/runway membuat tulisan pada bodi pesawat di sudut miring tetap blur oleh *mipmapping*.
> **Solusi:** jalankan `applyAnisotropy(root, maxAniso)` pada setiap `.glb` yang dimuat (`map`, `normalMap`, `roughnessMap`, `metalnessMap`, `emissiveMap` + `tex.needsUpdate = true`).

> [!IMPORTANT] 4. Konversi Sumbu Blender ke Three.js (`export_yup=True`)
> Blender memakai `(X, Y, Z)` *Z-up* (hidung `+Y`), sedangkan glTF/Three.js memakai `(X, Z, -Y)` *Y-up* (hidung **`-Z`**, ekor **`+Z`**).
> **Dampak:** selalu gunakan rumus `(x, y, z) -> (x, z, -y)` saat memasang *heat shimmer cone*, lampu flare, kabel GPU, dan pushback tug!

> [!CAUTION] 5. Sinkronisasi Durasi `audio.wav` vs Flag FFmpeg `-shortest`
> Saat video diperpanjang dari `24s` ke `32s`, bila `audio.wav` masih `24.000s`, maka FFmpeg `-shortest` akan **memotong video tepat di detik 24**.
> **Solusi:** selalu regenerasi `audio.wav` ke durasi eksak yang sama (`DURATION = 32.0`) sebelum menjalankan `node render_video.mjs`.

> [!TIP] 6. Material `clearcoat` Berlebih pada Sawah Membuatnya Silau Putih
> Sawah tergenang dengan `clearcoat: 1.0` & `envMapIntensity: 1.25` memantulkan langit pagi cerah langsung ke kamera sehingga tampak seperti **kotak krem polos**.
> **Solusi:** turunkan ke `roughness: 0.24`, `clearcoat: 0.45`, `clearcoatRoughness: 0.12`, `envMapIntensity: 0.42` + tingkatkan kontras baris bibit padi hijau.

> [!TIP] 7. Kontras CSS Variabel Tema Terang/Gelap di Storyboard HTML
> Pada inline HTML, kombinasi `background: var(--accent-surface)` + `color: var(--accent-foreground)` membuat teks segmen *pacing bar* tidak terbaca di mode terang.
> **Solusi:** pakai `color: var(--foreground)` dan selalu cek `html_preview` dengan `appearance: "light"` **dan** inspeksi screenshot hasilnya.

> [!TIP] 8. Threshold Tinggi pada `UnrealBloomPass` HDR
> Threshold default (`0.85–0.90`) membuat bodi mobil silver dan cat pesawat putih menjadi *blown-out*.
> **Solusi:** render dengan `HalfFloatType` + `NoToneMapping`, naikkan threshold bloom ke **`2.75–3.0`**, lalu lakukan **ACES Filmic tone mapping** di shader komposit akhir.

> [!TIP] 9. Geometri Mesin Pesawat: Prioritaskan Siluet Bersih di Kamera
> Meskipun CFM56-7B asli sedikit pipih di bawah (*hamster-pouch*), *super-ellipse* yang berlebihan pada close-up 3D terlihat penyok/"metot".
> **Solusi:** ubah ke lingkaran murni (`r_z_bot == r_z_top == r_x`, radius `1,030 m`) agar pantulan *chrome inlet lip* mulus sempurna dari semua sudut kamera.

> [!SUCCESS] 10. Multi-Pass Visual QA Gate (Hemat Waktu Render)
> Jangan langsung render 960 frame (`~21 menit`). Terapkan 4 gerbang cek:
> 1. Render studio Blender (`side`, `front`, `rear_3q`, `closeup`)
> 2. Render `--preview` 16 PNG Three.js (`~28 detik`)
> 3. HTML Draft Storyboard untuk ACC visual user
> 4. `ffprobe` + ekstraksi 6 frame langsung dari file MP4 hasil encode akhir.

> [!WARNING] 11. Screenshot JPEG Chrome Itu *Full Range*
> `-pix_fmt yuv420p` saja tetap menghasilkan `yuvj420p` *full range* BT.601. Banyak player dan platform membacanya sebagai *limited range*, sehingga kontras dan warna bergeser.
> **Solusi:** `-vf scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p` ditambah tag `-color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709`. Cek dengan `ffprobe`: harus `yuv420p`, `tv`, `bt709`.

> [!WARNING] 12. Pindahkan Kamera Sebelum Objek yang Membaca `camera.position`
> Di Skyline, percikan air dan hujan memakai `camera.position` sebelum kamera diperbarui, jadi selalu tertinggal satu frame. Hasil `seek(t)` ikut bergantung pada frame sebelumnya dan preview tidak sama dengan video final.
> **Solusi:** perbarui kamera di awal `updateWorldForTime`. Tes: `seek(9.2)` setelah frame yang berbeda harus menghasilkan gambar yang persis sama.

> [!TIP] 13. Path Relatif dan Three.js di Dalam Proyek
> Three.js r178 ada di `vendor/three/`, dan semua skrip memakai path relatif terhadap lokasinya sendiri. Jangan menulis `C:\...` lagi di skrip.

Lanjut ke: [[08-Panduan-Reproduksi-dan-Perintah]].
