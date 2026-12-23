# Manekin

Enam manekin 3D bertulang dengan 19 gerakan. Tidak ada satu pun yang punya mata: stickman dan polos berwajah kosong, semi detail punya hidung, bibir, telinga, dan kelopak yang tertutup rapat tanpa bola mata di baliknya.

| File | Tinggi | Titik | Tulang |
|---|---|---|---|
| `stick_pria.glb`, `stick_wanita.glb` | 178 cm, 166 cm | 13.586 | 38 |
| `polos_pria.glb`, `polos_wanita.glb` | 178 cm, 166 cm | 35.314 | 68 |
| `semi_pria.glb`, `semi_wanita.glb` | 178 cm, 166 cm | 48.778 | 68 |

1 unit = 1 meter, telapak kaki di lantai, wajah menghadap `+Z` di Three.js (`-Y` di Blender).

## Melihat

Jalankan di folder `3d-studio-lab`, lalu buka <http://localhost:8093/models/manekin/viewer.html>.

```powershell
python -m http.server 8093
```

Spasi untuk putar atau jeda, panah kiri dan kanan untuk maju per frame. `window.seek(t)` membekukan gerakan di detik ke-`t` untuk render video.

## Membuat ulang

```powershell
python buat.py
```

```powershell
python uji.py
```

```powershell
python ukur.py
```

`buat.py` menulis enam `.glb` dan `gerakan.json` (kecepatan lantai, kursi, kotak, bola). `uji.py` membaca balik file jadinya dan memeriksa setiap frame. `ukur.py` mengukur lingkar badan di file jadinya. Perlu numpy dan scipy. Blender tidak dipakai untuk membuat.

## Batas lolos uji

Diperiksa pada kulit di setiap frame, dan hasil lengkapnya ada di `hasil_uji.json`.

| Yang diuji | Batas |
|---|---|
| Kulit di bawah lantai | 2 mm |
| Kaki tergeser saat menapak | 5,5 mm per frame |
| Sambungan awal dan akhir gerakan | 1 mm |
| Hentakan satu frame | 5 mm |
| Bagian tubuh saling menembus | 3 mm, jari 4 mm |
| Daging menekan di lipatan sendi (siku, lutut, pinggul, ketiak) | 20 mm |
| Kursi, kotak, dan bola | 5 mm |
| Keseimbangan di gerakan yang diam di tempat | titik berat di atas tumpuan |

Saat mendarat dari lompat, kaki memang berhenti mendadak di lantai keras. Hentakan kaki di 5 frame itu dicatat terpisah (`mendarat`) dan tidak dinilai; badan, kepala, dan lengan tetap dinilai.

## Asal angka

Dari pengukuran:

- **Ukuran tubuh:** ANSUR II (2012), rata-rata 327 pria setinggi 173 sampai 183 cm dan 233 wanita setinggi 161 sampai 171 cm, semuanya berbadan sedang. Angkanya di `measurements.json`. Sumber: <https://www.openlab.psu.edu/ansur2/>
- **Bentuk anatomi:** *base mesh* MakeHuman, lisensi CC0, disetel sampai ukurannya sama dengan ANSUR II. Sumber: <https://static.makehumancommunity.org/about/license.html>
- **Jatuh dan melompat:** gravitasi 9,81 m/s².

Bukan dari pengukuran yang aku cek ulang ke sumbernya:

- Massa tiap bagian tubuh, letak sendi bahu, dan pembagian ruas jari memakai angka de Leva 1996 dan literatur sejenis yang ditulis dari ingatan.
- Kurva langkah jalan dan lari, serta sudut dan waktu setiap gerakan, disusun tangan lalu diuji.
- Lengan rileks memakai 0,92 (biseps) dan 0,96 (lengan bawah) dari ukuran ANSUR II yang diambil saat otot dikencangkan.
- Tinggi kepala dari dagu ke ubun-ubun (231 dan 217 mm) diturunkan dari ukuran lain.
- Stickman memakai ukuran ANSUR II dikali faktor gaya, misalnya kepala lebih lebar 15 sampai 18 persen. Faktor itu pilihan desain.

Selisih ukuran jadi dengan ANSUR II ada di `hasil_ukur.json`. Yang paling jauh: lebar pinggul (+4,5 sampai +5,7 persen) dan lingkar dada pria (+4,7 persen). Manekin diukur dengan lengan terbuka dan kaki agak renggang, sedangkan ANSUR II dengan lengan turun dan kaki rapat, jadi sebagian selisihnya dari posisi.

## Foto acuan

`refs/` berisi 25 foto acuan pose, dengan asal dan lisensi di `refs/sources.json`. Empat di antaranya berlisensi CC BY atau CC BY-SA (`lempar`, `melambai`, `tepuk_tangan`, `overhead_gymnast`), jadi nama pembuatnya wajib dicantumkan kalau folder itu dipublikasikan. Foto-foto itu tidak masuk ke dalam file model.
