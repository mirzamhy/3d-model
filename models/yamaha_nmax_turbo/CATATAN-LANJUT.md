# NMAX Turbo: status dan lanjutan (25-12-2026)

BELUM SELESAI. Belum ada GLB atau render akhir.

**Jadi:** kalibrasi 36 sudut, garis fitur 3D (`ukur/garis.json`), titik muka (`ukur/muka_ukur.json`), kulit awal: kowl, sayap bawah, tutup garpu, buntut, panel samping.

**Kekurangan kulit yang sudah terlihat:** alur r2/r2b di kowl masih bergelombang dekat lampu; buntut dan panel samping belum dibandingkan lagi setelah penghalusan terakhir (B19, U23).

**Lanjut:**
1. `lampu.py`/muka: buat permukaan kedalaman s(x,z) dari `muka_ukur.json` + garis lA-lD, lalu gambar kontur dari foto f32 di atasnya (kaca lampu, DRL bentuk L, dua proyektor, sein, moncong, paruh, kaca depan).
2. Spakbor depan, jok, behel, lampu belakang (`ekor.py`), dek, kokpit LCD+TFT, roda perunggu 13 inci, mesin, pernik. Pola: modul di `../honda_beat/parts/`.
3. Ganti tekstur salinan BeAT, sesuaikan kamera `studio.py`, lalu periksa (melayang, tabrak, periksa, inspect_glb), render, catat di note 24.

Versi yang dibangun: Indonesia Turbo (biru-abu doff, pelek perunggu, sub-tank perunggu, emblem emas, tombol SHIFT).
Uji: `bash coba.sh --bagian depan,belakang --cocok A25,A29,A32,B19 --sampel 10 --awalan t_`
