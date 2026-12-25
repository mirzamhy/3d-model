---
title: Ref-Kota
tags: [referensi, kota]
created: 2026-12-24
---
# Ref-Kota

Kembali ke [[16-Papan-Referensi]] · Aset: [[23-Aset-Kota-dan-Miniatur]]

**Skrip model:** `models/kota/bangun.py`

## Foto acuan
Fotonya disimpan di luar vault supaya vault tetap ringan: [models/kota/refs](file:///C:/Mirza%20Personal/3d-studio-lab/models/kota/refs), satu folder per objek.
Semuanya dari Wikimedia Commons. Pembuat, lisensi, dan tautan aslinya ada di `credits.json` tiap folder. Foto yang salah objek dicatat di `tolak.json` supaya tidak terunduh lagi.

Melihat foto satu objek sebagai lembar kontak:

```powershell
python models\kota\alat\lembar_refs.py lembar.jpg ruko mal --kolom 8
```

Menambah foto untuk objek yang masih kurang (aman diulang):

```powershell
python models\kota\alat\ambil_refs.py ruko mal
```

<!-- jumlah:mulai -->
**1101 foto untuk 91 objek.** 91 objek punya 10 foto atau lebih.
<!-- jumlah:selesai -->

Modul jalan (jalan_lurus, pertigaan, tikungan, rel_lurus, jalur_layang) memakai foto jalan_kota, persimpangan, dan rel_perlintasan. Mobil polisi dan taksi memakai foto sedan.

## Ukuran yang diketahui

| Objek | Ukuran atau aturan | Sumber |
| :--- | :--- | :--- |
| Bajaj | dimensi Bajaj RE | [Bajaj Auto](https://www.bajajauto.com/en-ug/three-wheelers/re-4s-petrol) |
| Bus kota | sasis OH 1626 L | [Mercedes-Benz Bus](https://www.mercedes-benz-bus.com/en_ID/models/oh-1626-l.html) |
| Mobil MPV | Avanza 2022 | [Auto2000](https://auto2000.co.id/berita-dan-tips/dimensi-avanza-terbaru-2022) |
| Motor sport | CB150R | [Autofun](https://www.autofun.co.id/berita-motor/Selisik-Spesifikasi-Honda-CB150R-Streetfire-2021-Ternyata-makin-Ringan-27208) |
| Motor bebek | Supra X 125 | [Autofun](https://www.autofun.co.id/motor/honda/supra-x-125-fi/honda-supra-x-125-fi-spoke-fi/spesifikasi) |
| Motor matik | BeAT | [detik Oto](https://oto.detik.com/motor/d-7372757/spesifikasi-honda-beat-baru-pakai-keyless-konsumsi-bbm-60-km-l) |
| Pikap | New Carry | [Carmudi](https://www.carmudi.co.id/journal/suzuki-new-carry-pick-up-kini-lebih-menguntungkan-bagi-pengusaha/) |
| Truk boks | Canter FE 74 HD | [oto.com](https://oto.com/en/truk-baru/mitsubishi/colt-fe-74-hd/spesifikasi) |
| Ambulans | HiAce Commuter | [Toyota Astra](https://www.toyota.astra.co.id/sites/default/files/2022-04/brochures/leaflet_hiace_080422.pdf) |
| Truk kontainer | Hino SG 280 TH | [oto.com](https://oto.com/en/truk-baru/hino/ranger-tractor-head-sg-280-th/spesifikasi) |
| KRL | seri 205 | [Wikipedia](https://en.wikipedia.org/wiki/205_series), [INKA](https://www.inka.co.id/produk/kereta-rel-listrik-krl?locale=en) |
| Derek STS | deskripsi teknis | [Liebherr](https://www-assets.liebherr.com/media/bu-media/lhbu-mcc/downloads-and-brochures/brochures/lcc/liebherr-sts-cranes-technical-description.pdf) |
| Trotoar dan ramp | aksesibilitas | [Buku Saku Disabilitas DKI](https://dcktrp.jakarta.go.id/web-dcktrp-be/storage/ppid/informasi_publik/Buku%20Saku%20Disabilitas%20(Final).pdf) |
| Lajur jalan | Pedoman Desain Geometrik Jalan 2021 | [BPJT](https://simk.bpjt.pu.go.id/file_uploads/ketentuan/PEDOMAN_DESAIN_GEOMETRIK_JALAN_FINAL__pdf_04-11-2021_06-44-13.pdf) |
| Zebra cross dan garis henti | PM 67/2018 | [BPK](https://peraturan.bpk.go.id/Download/93272/PM_67_TAHUN_2018.pdf) |

Ukuran lain yang belum punya sumber ada di bagian akhir [CATATAN-KERJA.md](file:///C:/Mirza%20Personal/3d-studio-lab/models/kota/CATATAN-KERJA.md).
