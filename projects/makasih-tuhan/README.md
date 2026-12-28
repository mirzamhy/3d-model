# Makasih Tuhan: clay previs

Satu dunia, satu kamera, tanpa potongan. Dadu memimpin, kamera mengikuti.

## 10,75 detik (sekarang)

`model/clay_11detik.py` dan `video/clay_11detik_v1.mp4`. Frame 0-181 diambil dari klip 9 detik di bawah, frame 182-257 dirender baru.

| Frame | Lirik | Huruf | Kamera |
| --- | --- | --- | --- |
| 212-237 | ambil gelas ku | dua baris goresan kuas, ditulis lalu terhapus | menoleh ke kanan mengikuti gelas yang terangkat |
| 228-257 | TUANG | cairan kental, tiap huruf mengucur ke gelasnya | terbang mundur ke depan deretan gelas |
| 232-257 | (pesta) | MENANG bubar jadi hujan chip, dadu nyemplung di frame 247, konfeti, gelas tamu melompat di ketukan | berhenti pelan |

Render ulang:

    blender -b --factory-startup --python model/clay_11detik.py -- --out <folder> --res 1280x720 --spp 16 --frames 182-257 --buang depan

Render dalam satu rentang utuh: menambah angka acak di tengah skrip menggeser posisi chip, jadi sambungan harus sebelum frame 185.

Berikutnya: "fokus ku kerja, bukan perempuan", mulai frame 258.

## 9 detik

`model/clay_9detik.py` dan `video/clay_9detik_v1.mp4`. Frame 0-103 diambil dari versi 2 di bawah, frame 104-215 dirender baru.

| Frame | Lirik | Huruf | Kamera |
| --- | --- | --- | --- |
| 120-133 | (SUSAH melenting) | himpitan lepas, dadu terlempar | melompati SUSAH |
| 130-150 | kejar semua | marka jalan | mengejar dadu di jalan |
| 137-168 | PELUANG | tujuh pintu, hurufnya lubang bercahaya | masuk lewat pintu U, malam jadi terang |
| 168-184 | sekarang ku | kuas hitam di lantai | melintas di atasnya |
| 176-215 | MENANG | tumpukan chip, dadu mendarat di atas E | mendekat dari bawah, gelas kosong di kanan |

Render ulang (dua bagian supaya lebih cepat):

    blender -b --factory-startup --python model/clay_9detik.py -- --out <folder> --res 1280x720 --spp 16 --frames 104-145 --buang belakang
    blender -b --factory-startup --python model/clay_9detik.py -- --out <folder> --res 1280x720 --spp 16 --frames 146-215 --buang depan

## 5 detik versi 2

Semua huruf digambar sendiri di `model/huruf.py`, tanpa file font. Kamera satu tarikan.

| Frame | Lirik | Huruf | Kamera |
| --- | --- | --- | --- |
| 0-24 | aku TARUHAN | poster dangdut, lubangnya sekop, hati, wajik; huruf melompat saat dadu memantul | merayap rendah di atas meja |
| 17-42 | tapi gak pake | kapur, ditulis di atas felt | naik, lihat dari atas, mulai berputar |
| 43-54 | UANG | tumpukan lembar uang | menukik ke belakang dadu |
| 54-70 | (dihantam) | lembar uang berhamburan | menembus UANG |
| 70-88 | (jatuh) | | terjun sambil berputar, terang jadi malam |
| 77-98 | dulu hidup | ditulis pensil di kertas | menarik mundur |
| 86-119 | SUSAH | bengkak, retak, melorot dihimpit buku | mendarat di depan meja kerja |

Render ulang:

    blender -b --factory-startup --python model/clay_5detik_v2.py -- --out <folder> --res 1280x720 --spp 16

Lembar contoh huruf:

    blender -b --factory-startup --python model/contoh_huruf.py -- <keluar.png>

## 5 detik versi 1

`model/clay_5detik.py` dan `video/clay_5detik_v1.mp4`. Pakai font Windows, kamera menggeser ke kanan.

24 fps, 134 BPM (1 ketuk = 10,75 frame). Belum ada audio. Titik ketuk dihitung dari BPM, belum dicocokkan ke lagu.
Acuan gerak: Download 44 (@ripkuroi).
