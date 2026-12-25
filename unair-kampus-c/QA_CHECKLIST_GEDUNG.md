# QA Checklist & Post-Mortem — Pemodelan Gedung 3D UNAIR Kampus C

Catatan wajib sebelum menyatakan **setiap gedung 3D** selesai. Disusun dari evaluasi defect yang sempat terlewat pada **Gedung #1 (Rektorat UNAIR 2025–2026)** agar **tidak pernah terulang** pada Gedung #2 (Masjid Ulul 'Azmi) dan seterusnya.

---

## 1. Post-Mortem: Apa yang Sempat Luput & Penyebabnya

| # | Defect yang Sempat Luput | Akar Masalah (Kenapa Terlewat) | Aturan Pencegahan Permanen |
|---|---|---|---|
| 1 | **"Tali melayang"** (4 balok jurai diagonal melintang di udara antara atap bawah & atas) | Salah tafsir garis jurai di foto resolusi rendah + tidak melakukan *crop-check* siluet atap melawan langit. | **Selalu verifikasi siluet atap terhadap foto drone 2025–2026**, dan cek crop khusus bagian atap & sudut tritisan di render. |
| 2 | **Ujung puncak mustaka terpotong kuping bubungan** | Memakai `limas()` di denah persegi panjang (`W ≠ D`) yang secara matematis menghasilkan bubungan horizontal, bukan puncak piramida lancip 1 titik. | Untuk atap lancip/bermahkota, **hitung geometri puncak secara eksplisit** agar semua bidang bertemu di 1 titik apex / pangkal mahkota tanpa kuping bubungan. |
| 3 | **Overlap jendela clerestory & slab atap tembus genteng** di sisi belakang Balairung | Render verifikasi awal hanya fokus tampak depan & 3/4 depan; tidak ada kamera langsung sisi Timur & Belakang (Utara). | **Wajib render 360° penuh (minimal 6–7 sudut):** Depan, 3/4 Depan, Close-up Fasad/Pintu, Close-up Atap/Puncak, Sisi Timur, Sisi Barat, dan Sisi Belakang. |
| 4 | **Medali logo terpotong lis cornice** di close-up | Hanya mengecek jarak jauh, tidak memverifikasi clearance koordinat Y/Z antar elemen bertumpuk. | Wajib cek **render close-up setiap titik sambungan** (cornice–medali, balustrade–jendela, kolom–plinth, atap–dinding). |
| 5 | **Jumlah bendera kurang 1 (FIKKIA Banyuwangi terlewat)** | Mengandalkan daftar lama (16) tanpa cross-check data resmi UNAIR 2025–2026 (`16 Fakultas + 1 Sekolah Pascasarjana = 17`) & tanpa menghitung tiang 1 per 1 di foto drone. | **Hitung elemen berulang secara eksplisit** (jumlah tiang, kolom, lantai, bay jendela, kubah/menara, anak tangga) dan cocokkan 1:1 dengan data & foto terbaru 2025–2026. |
| 6 | **Tekstur & material awal terlalu sederhana** (soffit ikut biru, genteng salmon-pink, marmer pakai `batu_kali`, balustrade besi tipis) | Langsung coding dari foto terbatas tanpa audit multi-angle & kalibrasi warna AgX terlebih dulu. | **Audit multi-sudut (foto + video drone 2025–2026) & siapkan tekstur PBR 1024px (`_d/_n/_r` + AO)** *sebelum* mulai menulis geometri. |

---

## 2. Gate Wajib Sebelum Melaporkan Gedung Selesai

Setiap gedung (Masjid Ulul 'Azmi, GKB NANO & NANI, Student Center, FST, FKM, ACC, GOR, ITD, RSUA, dll.) **WAJIB** lulus seluruh gate berikut:

1. **Gate 1 — Audit Referensi 2025–2026 & Satelit Zoom 20 Lengkap:**
   - Wajib unduh & zoom-crop **Google Satellite Zoom 20 ©2026 (`~14 cm/px`)** + cetak koordinat poligon OSM lokal *sebelum* mulai coding agar posisi sayap, kanopi, menara, dan bangunan samping 100% presisi.
   - Kumpulkan & cek foto/video drone terbaru (depan, samping kiri/kanan, belakang, atap/puncak, fungsi ruang lantai 1 vs 2, dan close-up material).
   - Hitung eksak semua elemen berulang (kolom, lantai, bay jendela, tiang, anak tangga, bukaan).
2. **Gate 2 — Standar Tekstur PBR & Asset `glb_v2`:**
   - Wajib pakai tekstur PBR high-res (`diffuse + normal + roughness` + AO crevice) terkalibrasi AgX — dilarang memakai tekstur generik yang salah material (mis. `batu_kali` untuk marmer) atau warna pucat/plastik.
   - Wajib pakai interior backing gelap di balik kaca reflektif.
   - Vegetasi & perabot wajib pakai asset detail `models/kota/glb_v2/` atau daun 3D — dilarang icosphere/low-poly blob.
3. **Gate 3 — Inspeksi Visual 360° + Crop Detail:**
   - Wajib render & inspeksi manual semua sisi: **Depan, 3/4, Samping Timur, Samping Barat, Belakang, Close-up Pintu/Detail, dan Close-up Atap/Puncak**.
   - Cek khusus: **zero floating geometry**, **zero z-fighting/slab clipping**, **zero overlapping openings**, dan **siluet atap bersih terhadap langit**.
4. **Gate 4 — Verifikasi Teknis GLB & Tampilan Inline:**
   - Cek struktur binary GLB (jumlah mesh, material, packed textures, animasi jika ada, 0 error export).
   - Verifikasi hasil render secara visual dari semua sudut sebelum dinyatakan selesai.
