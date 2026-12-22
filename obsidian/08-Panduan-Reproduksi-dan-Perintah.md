---
title: Panduan Reproduksi & Perintah PowerShell 5.1
tags:
  - guide
  - pipeline
  - cli
created: 2026-12-22
---

# 08 — Panduan Reproduksi & Perintah PowerShell 5.1

Cheat sheet perintah siap pakai (Windows PowerShell 5.1 — gunakan `;`, bukan `&&`) untuk membangun ulang seluruh aset dan video Bandara Juanda v3.

Kembali ke [[Home]] · Lihat [[01-Arsitektur-Pipeline-3D-Video]].

---

## 1. Rebuild Model Hero Garuda B737-800 (4K + Mesin Bulat + Lion/Citilink 2K)

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python "C:\Mirza Personal\3d-studio-lab\juanda-airport\models\build_b737_garuda.py"
```

*Output:*
- `juanda-airport\models\b737_garuda.glb` (`6,63 MB`, `81.978` tris)
- `juanda-airport\models\liveries\{lion,citilink}_{fuselage,tail,winglet}_bc.png`
- `juanda-airport\models\renders_b737\*.png`

---

## 2. Rebuild Aset Bandara Lainnya (Opsional)

```powershell
$bl = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$m  = "C:\Mirza Personal\3d-studio-lab\juanda-airport\models"
& $bl --background --python "$m\build_juanda_terminals.py"
& $bl --background --python "$m\build_atc_tower.py"
& $bl --background --python "$m\build_airport_life.py"
```

---

## 3. Generate Soundtrack 32.000s Exact (`48 kHz` Stereo)

```powershell
python "C:\Mirza Personal\3d-studio-lab\juanda-airport\video\make_juanda_audio.py"
```

*Target metrik:* `Duration: 32.000s (1536000 samples @ 48000 Hz, 2ch 16-bit PCM)`, `Peak: -1.00 dBFS`, `Clipped: 0`.

---

## 4. Validasi Sintaks & Render Preview 16 PNG Keyframe (~28s)

```powershell
Set-Location "C:\Mirza Personal\3d-studio-lab\juanda-airport\video"
node --check scene.js; if ($LASTEXITCODE -eq 0) { node render_video.mjs --preview }
```

*Output:* `preview_frames_v3\t_01p8s.png` s/d `t_31p0s.png`.

---

## 5. Render Penuh 960 Frame MP4 (~21 menit di Radeon 780M)

```powershell
Set-Location "C:\Mirza Personal\3d-studio-lab\juanda-airport\video"
node render_video.mjs
```

*Output:* `juanda_takeoff_reel.mp4` (`720×1280`, `30 fps`, `960` frame, `32.000s`, H.264 CRF 17 + AAC 192k).

---

## 6. Verifikasi Final `ffprobe` & Ekstraksi Frame Cek

```powershell
$mp4 = "C:\Mirza Personal\3d-studio-lab\juanda-airport\video\juanda_takeoff_reel.mp4"
ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels -of json $mp4
ffmpeg -y -v error -ss 21.8 -i $mp4 -frames:v 1 "C:\Mirza Personal\3d-studio-lab\juanda-airport\video\verify_frames_v3\f_21p8s.png"
```

---

## 7. Cek Pose WALL-E

```powershell
Set-Location "C:\Mirza Personal\3d-studio-lab"
python -m http.server 8123 --bind 127.0.0.1
```

Buka `http://localhost:8123/models/walle/rig_test.html`. Kontrol sendinya dijelaskan di bagian atas `models/walle/walle_rig.js`.

---

## 8. Daftar Ide Pengembangan Berikutnya (Opsional)
- [ ] Render versi **Full HD `1080×1920`** (tinggal ubah `WIDTH/HEIGHT` di `scene.js`, `scene.html`, & `render_video.mjs`).
- [ ] Render versi **16:9 widescreen** sinematik plane-spotting.
- [ ] Ganti audio dengan lagu eksternal `.mp3` atau tambah rekaman suara *callout* ATC asli (`TTS` + filter radio VHF `300–3000 Hz`).
- [ ] Produksi reel berikutnya memakai model **[walle.glb](file:///C:/Mirza%20Personal/3d-studio-lab/models/walle/walle.glb)** (`8,34 MB`) yang sudah ber-rig di folder `models/walle/`.
