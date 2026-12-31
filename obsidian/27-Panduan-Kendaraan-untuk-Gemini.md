---
title: Panduan Kendaraan untuk Gemini
tags: [kendaraan, model-3d, blender, sop, prompt, gemini]
created: 2026-12-29
---
# 27 — Panduan Kendaraan untuk Gemini

Alur yang dipakai Claude untuk membuat Mercedes-AMG GT3, ditulis supaya bisa dijalankan Gemini. Isinya urutan kerja, syarat lolos tiap tahap, dan perintah siap tempel.

Kembali ke [[Home]] · Pelajaran lengkap per kendaraan: [[24-Alur-Kerja-Kendaraan-Detail]] · Prinsip bodi: [[18-Playbook-Prompt-dan-Pipeline-v2]]

## Contoh yang boleh ditiru

| Model | Pakai sebagai contoh? |
| :--- | :--- |
| `mercedes_amg_gt3`, `bmw_m4_gt3`, `ferrari_296_gt3`, `lamborghini_huracan_gt3` | Ya, untuk mobil balap (luar saja) |
| `honda_hrv`, `honda_brio`, `toyota_avanza` | Ya, untuk mobil biasa dengan kabin dan pintu |
| `honda_vario_160_v3`, `yamaha_nmax_turbo` | Ya, untuk motor |
| `skyline_r34`, `toyota_gr86_custom`, `porsche_911_gt3rs` | Jangan. Bodinya tidak dibangun dengan alur ini |

## Inti caranya

Bentuk bodi **dihitung dari foto**, bukan dikarang lewat rumus. Detail kecil baru dipasang setelah bentuk besarnya cocok dengan foto.

Pembanding: GR86 punya 665 ribu segitiga, Mercedes 366 ribu. GR86 lebih ramai, tetapi ada celah bolong di sekitar lampunya. Menambah segitiga tidak memperbaiki bentuk yang salah.

## Sistem koordinat

- Saat mengukur: `x` ke kanan, `s` ke belakang dari as roda depan, `z` ke atas. Satuan meter.
- Mobil simetris, jadi cukup ukur satu sisi (`|x|`). `_L` dan `_R` adalah kiri dan kanan mobil dari kursi pengemudi.
- Di Blender depan mobil menghadap `+Y`, dan `y = WB/2 - s`.

## Tahap 1: Data dan foto

1. Tetapkan satu tipe: tahun, varian, paket bodi. Foto tipe lain merusak ukuran.
2. Catat panjang, lebar, tinggi, jarak sumbu roda, dan ukuran ban, beserta sumbernya.
3. Kumpulkan 8 sampai 12 foto tajam, lebar minimal 1.600 piksel. Mercedes memakai 11 foto.
   - samping kiri, depan, belakang
   - serong depan kiri dan kanan, serong belakang kiri dan kanan
   - foto dekat lampu, roda, dan buritan
4. Simpan foto di luar repo. Beri nama pendek seperti `S1.jpg`. Jangan diawali `K` atau `I`, karena alatnya membaca itu sebagai foto kabin.

**Lolos kalau:** semua sisi terlihat di minimal dua foto dari arah yang berbeda jauh.

Siapkan folder (contoh):

```powershell
python tools\mulai_kendaraan.py skyline_r34_v2 "C:\Mirza Personal\foto-acuan\r34" "C:\Mirza Personal\kerja-ukur\r34"
```

Perintah `ba.py`, `kurva.py`, `titik3.py`, dan `potong.py` dijalankan dari folder `models/<nama>/ukur`. Perintah `dekat.py` dan `tindih.py` dijalankan dari `models/<nama>`. Gambarnya keluar di folder kerja.

## Tahap 2: Kamera tiap foto

1. Pilih 30 sampai 45 titik yang mudah dikenali: pusat roda, sudut lampu, sudut kaca, ujung sayap, gagang pintu.
2. Tulis letak pikselnya di `ukur/titik.py`. Perbesar foto dulu, jangan membaca dari foto kecil.
3. Ganti angka khusus Mercedes di `ukur/ba.py`:

| Di `ba.py` | Isi dengan |
| :--- | :--- |
| `WB` | jarak sumbu roda |
| `g` | tebakan letak 3D tiap titik |
| `az`, `D0`, `hh` | arah, jarak, dan tinggi kamera kira-kira tiap foto. `az`: 0 = dari depan, 90 = dari kiri, 180 = dari belakang, minus = dari kanan |
| `f0` | tebakan panjang fokus dalam piksel |
| `SOFT` | titik yang bacaannya kurang pasti |
| baris `return np.concatenate` di `res` | tinggi pusat roda, setengah lebar resmi, titik yang ada di garis tengah, dan foto yang memakai lensa sama |

4. Jalankan dari folder `ukur`:

```powershell
python ba.py "C:\Mirza Personal\kerja-ukur\r34\info.json"
```

**Lolos kalau:** sisa tengah (*median*) sekitar 4 piksel atau kurang pada foto selebar 2.560 piksel. Mercedes 2,8 secara keseluruhan dan 2,0 sampai 3,9 per foto. Titik dengan sisa besar dibaca ulang, bukan dihapus supaya angkanya bagus.

Setelah lolos, salin `data/kamera.json` menjadi `data/kamera_akhir.json`. Berkas kedua inilah yang dibaca pembangun model.

## Tahap 3: Garis bodi

1. Daftar semua garis yang membentuk mobil: tepi kap, garis lampu, lengkung roda, garis pintu, garis jendela, tepi bagasi, bumper.
2. Isi `POT` di `ukur/kurva.py` dengan potongan foto, lalu buat potongan berkisi: `python potong.py a1 b1`.
3. Baca garisnya dari potongan itu ke `ukur/jejak.txt`. Satu garis dibaca di minimal dua foto.
4. Hitung garis 3D: `python kurva.py`. Titik sudut penting: `python titik3.py`.
5. Periksa dari akar repo: `python tools\cek_garis.py <nama_model> <setengah_lebar_meter>`. Spion dan bilah samping memang boleh melewati lebar bodi.

**Hasil `kurva.py` adalah draf.** Di Mercedes, 7 dari 35 garis menyeberang garis tengah mobil dan ada yang kepanjangan di ujungnya. Titik simpul harus dirapikan dulu, seperti di `models/mercedes_amg_gt3/parts/bentuk.py`:

- Titik temu antar panel ditulis sekali dan diberi nama, lalu dipakai semua garis yang bertemu di sana.
- Garis di tengah mobil dipaksa ke `x = 0`.
- Ujung garis ditarik tepat ke titik temunya.

**Lolos kalau:** garis yang sudah dirapikan jatuh di garis foto saat ditindihkan, di minimal dua foto dari arah berbeda.

## Tahap 4: Permukaan panel

1. Satu panel = satu permukaan licin yang melewati garis tepinya (`alir` dan `muka` di `bentuk.py`, `kulit` di `kulit.py`).
2. **Dua panel yang bersebelahan memakai garis tepi yang sama persis.** Inilah yang membuat celahnya rapat.
3. Celah antar panel sekitar 1,8 mm, tepinya dilipat masuk 12 mm seperti pelat asli.
4. Beri titik bantu di tengah panel yang lebar. Tanpa itu, panel samping Mercedes menggelembung 40 mm.
5. Render tanah liat dan zebra sebelum memasang detail apa pun.

Urutannya: kap, spatbor, bumper depan, pintu, samping, atap, bagasi, bumper belakang, lalu kaca.

**Lolos kalau:** garis zebra mengalir tanpa patah, tidak ada lubang, dan lebar **tiap panel** cocok, bukan hanya kotak luarnya.

**Dilarang:** satu bodi besar yang dilubangi *boolean*, garis pintu dari strip hitam tempelan, atau *Decimate* pada kulit bodi.

## Tahap 5: Cocokkan bentuk dengan foto

1. Render model dari kamera foto (`cocokkan` di `parts/studio.py`), lalu sandingkan dan tindihkan dengan `ukur/tindih.py`.
2. Tulis daftar bedanya: bagian mana, beda berapa, ke arah mana.
3. Perbaiki yang paling besar dulu, lalu ulangi.

**Lolos kalau:** semua yang terlihat di foto sudah dibandingkan, termasuk bentuknya dan bukan hanya letaknya. Jangan lanjut ke detail sebelum tahap ini lolos.

## Tahap 6: Detail per bagian

Satu bagian selesai dulu, baru pindah: lampu depan, gril dan saluran udara, roda dan rem, lampu belakang, difuser dan knalpot, sayap, spion, kabin yang terlihat lewat kaca.

- Lampu punya ruang cekung, reflektor, lampu di dalamnya, lalu kaca penutup.
- Lubang udara benar-benar berlubang dan ada isinya di belakang.
- Tiap bagian dirender dekat di samping foto dekatnya.
- Lapisan gelap di balik panel menutup celah, tetapi tidak boleh menembus keluar.

## Tahap 7: Warna, ekspor, dan uji

1. Bahan dan corak dipasang terakhir.
2. Ekspor GLB, lalu periksa **berkas GLB-nya**, bukan hanya berkas kerjanya.
3. Jalankan pemeriksaan wajib:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python tools\inspect_glb.py -- models\<nama>\<nama>.glb models\<nama>\inspeksi --all-passes
```

4. Buat tabel ukuran model dibanding data resmi. Selisih panjang, lebar, dan tinggi Mercedes 1 sampai 2 mm.
5. Untuk game, bangun ulang kulit dengan jala lebih renggang dan gabungkan bagian per poros. Contohnya `ringan.py`.

## Yang disalin dan yang ditulis baru

| Berkas di `models/mercedes_amg_gt3` | Perlakuan |
| :--- | :--- |
| `ukur/` | sudah disalin oleh `mulai_kendaraan.py`, isi datanya |
| `parts/dasar.py`, `kulit.py`, `alat.py`, `bantu.py`, `common.py`, `studio.py`, `rakit.py` | salin, lalu ganti ukuran mobil di awal `common.py`, nama berkas GLB di `bangun.py`, dan nama koleksi `AMG_GT3` |
| `parts/bentuk.py` | salin fungsinya, **semua angka titik ditulis baru** |
| `parts/bodi.py`, `muka.py`, `belakang.py`, `aero.py`, `kabin.py`, `corak.py`, `dekal.py` | contoh cara menulis saja, bentuknya khusus Mercedes |

Alamat folder sementara di `l.py` dan `z.sh` juga harus diganti kalau disalin.

## Perintah siap tempel

Pakai satu percakapan per tahap. Kalau semua tahap diminta sekaligus, Gemini cenderung melompat ke detail. Ganti isi `<...>` dan lampirkan fotonya.

### Aturan pembuka (tempel di awal setiap percakapan)

```text
Baca AGENTS.md dan obsidian/27-Panduan-Kendaraan-untuk-Gemini.md sampai habis.
Mobil: <merek, tipe, tahun, varian>. Folder model: models/<nama_baru>. Folder kerja: <folder_kerja>.
Aturan:
- Kerjakan HANYA tahap yang kuminta, lalu berhenti dan laporkan.
- Jangan mengarang ukuran. Setiap angka bodi harus berasal dari data resmi atau foto. Kalau terpaksa menebak, tandai "TEBAKAN" dan sebutkan alasannya.
- Jangan menimpa model lama. Jangan commit.
- Setelah setiap render, buka gambarnya dan sebutkan minimal 5 perbedaan dari foto sebelum bilang selesai.
- Laporan berisi: angka hasil uji, gambar yang kamu lihat, dan apa yang belum pasti.
```

### Tahap 1 dan 2

```text
Kerjakan tahap 1 dan 2. Folder sudah disiapkan dengan tools/mulai_kendaraan.py.
Baca minimal 30 titik di sebanyak mungkin foto dengan memperbesar potongannya. Isi ukur/titik.py, ganti semua angka khusus Mercedes di ukur/ba.py, lalu jalankan.
Tampilkan sisa piksel per foto dan 10 titik terburuk. Baca ulang titik terburuk sampai median sekitar 4 piksel atau kurang.
Jangan membuat mesh apa pun.
```

### Tahap 3

```text
Kerjakan tahap 3. Buat dulu daftar garis bodi yang akan diukur.
Baca tiap garis di minimal dua foto lewat potongan berkisi, hitung dengan kurva.py, lalu jalankan tools/cek_garis.py.
Anggap hasilnya draf. Rapikan di parts/bentuk.py: titik temu antar panel ditulis sekali dan dipakai bersama.
Tindihkan semua garis yang sudah dirapikan ke foto dan tunjukkan gambarnya. Jangan membuat panel dulu.
```

### Tahap 4 dan 5

```text
Kerjakan tahap 4 untuk <kap dan spatbor> saja. Satu panel satu permukaan, dan garis tepi yang bersebelahan harus memakai data yang sama.
Dilarang memakai boolean untuk memotong bodi, strip hitam sebagai celah, atau Decimate.
Render tanah liat dan zebra, lalu render dari kamera foto dan sandingkan dengan fotonya.
Tulis tabel perbedaan: bagian, arah, kira-kira berapa mm. Perbaiki yang terbesar, ulangi sampai tidak ada beda bentuk yang jelas.
```

### Tahap 6

```text
Bentuk bodi sudah lolos dan tidak boleh diubah. Kerjakan tahap 6 untuk <lampu belakang> saja.
Bandingkan dengan foto dekat yang kulampirkan. Buat ruang cekung, isi lampu, dan kaca penutupnya.
Periksa dari 3 sudut dekat: tidak ada celah bolong, bagian melayang, atau yang menembus bodi.
```

### Kalau hasilnya masih beda

```text
Bagian <...> masih beda dari foto. Jangan menambah detail dan jangan mengubah bagian lain.
Render dari kamera foto <S1>, tindihkan, lalu ukur selisihnya. Jelaskan dulu penyebabnya: titik ukur, garis tepi, atau permukaan di antaranya. Baru perbaiki penyebab itu.
```

## Tanda Gemini mulai melenceng

| Yang terlihat | Yang harus diminta |
| :--- | :--- |
| Langsung menulis satu skrip besar untuk seluruh mobil | Berhenti, kembali ke tahap 2 |
| Bilang "sudah sesuai foto" tanpa gambar tindih | Minta gambar tindih dan angka selisihnya |
| Angka bodi bulat semua, seperti 0,80 atau 1,50 | Tanyakan dari foto mana angka itu |
| Menambah baut dan karbon saat bentuk belum cocok | Tolak, kembali ke tahap 5 |
| Garis pintu hanya garis hitam | Minta panel terpisah dengan garis tepi bersama |

## Batasnya

- Gemini harus bisa membuka gambar hasil render. Tanpa itu tahap 5 tidak jalan.
- Alur ini belum pernah diuji dengan Gemini. Coba dulu pada satu panel, misalnya kap Skyline, sebelum mengerjakan seluruh mobil.
- Foto acuan hanya untuk mengukur. Jangan dimasukkan ke repo atau dibagikan.
