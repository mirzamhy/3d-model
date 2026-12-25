# Kota Miniatur

Empat miniatur dari pustaka `models/kota/glb_v2` (101 objek, tiga tingkat bentuk): **kota**, **perkotaan**, **pelabuhan**, **pedesaan**.
Bisa dijelajahi langsung di peramban, dan ada versi videonya (48 detik, 12 shot, 1920x1080, 30 fps).

## Menjelajah

```powershell
python -m http.server 8095 --directory "C:\Mirza Personal\3d-studio-lab"
```

Buka `http://localhost:8095/projects/kota-miniatur/video/index.html?peta=kota`. Seret untuk memutar, gulir untuk mendekat.
Menu di layar mengganti miniatur dan tingkat bentuk (otomatis, sederhana, semi, detail), menyalakan kamera otomatis, dan menjeda.

## Susunan
- `project.json` naskah shot. `mulai`/`akhir` = waktu di dalam simulasi miniatur itu, `start`/`end` = waktu di video.
- `model/aset.json` daftar model dan kategorinya. Modelnya tetap di `models/kota/glb_v2`, tidak disalin ke sini.
- `video/tata/<peta>.js` tata letak tiap miniatur. `video/alat.js` alat susun (jalan, arus, kereta, derek, kapal, listrik).
- `video/lalin.js` lalu lintas: jarak aman antar kendaraan, lampu, palang kereta, bundaran.
- `video/dunia.js` mesin adegan (instancing, tingkat detail menurut jarak, air, langit, kabut, bloom).
- `video/audio/make_audio.py` suara, seluruhnya dibuat dengan rumus.
- `reference/qa/lapisan_qa.jpg` pemeriksaan wireframe, clay, PBR tanpa kabut, dan hasil akhir.

## Perintah (dari folder `projects/kota-miniatur/video`)
```powershell
node uji.mjs
```
Uji tata letak: tabrakan, benturan dengan benda diam, roda di jalan, tapak bertumpuk, siklus derek.
```powershell
node papan.mjs
```
Papan cerita 12 shot.
```powershell
node render_video.mjs
```
Render penuh. Bisa dilanjutkan kalau terputus: frame yang sudah ada dilewati. `--peta=kota` untuk satu miniatur, `--gabung` untuk encode saja.

Setelah model atau tata letak berubah, hapus dulu `frame/final`, karena frame lama tidak dirender ulang.
