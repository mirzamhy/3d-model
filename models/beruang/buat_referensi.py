"""Halaman pilihan acuan beruang -> referensi.html. Memakai kerangka halaman ../kendaraan_berikutnya/referensi.html. python buat_referensi.py"""
import json, re

f = lambda *a: [dict(p=x.split()[0], i=x.split()[1]) for x in a]
DATA = [
    dict(id="jenis", nama="Jenis", kelompok=[dict(nama="Beruang yang mana?", catatan="Pilih satu. Ukuran di bawah tiap nama berasal dari sumber data satwa, bukan kira-kira.", gaya=[
        dict(kode="J1", nama="Grizzly (beruang cokelat)", ciri="Punuk bahu, muka cekung, bulu cokelat lebat, cakar panjang. Tinggi bahu 90–150 cm.", foto=f(
            "702350504359773433 81/3f/a3/813fa3af99a8ab87b876a08313972c25.jpg", "783344928909589961 48/12/f8/4812f80d11d760fab9b20834ea211379.jpg", "843228730277334065 d3/23/31/d32331c3448845b45238c5624f90131c.jpg",
            "299700550184903195 8e/61/ca/8e61ca4b00fbbeae3e5c8157f79610e1.jpg", "121526889919861948 ff/1b/fd/ff1bfdaa4e1becd1ea438fd81e3ff504.jpg")),
        dict(kode="J2", nama="Beruang madu", ciri="Beruang asli Indonesia dan yang terkecil. Bulu hitam pendek, moncong terang, tanda kuning di dada, cakar lebih dari 10 cm. Tinggi bahu sekitar 70 cm.", foto=f(
            "394909461093553635 2b/e2/72/2be2721c4e152d41066414d805a304ff.jpg", "738449670126562650 c1/89/b9/c189b921bc106665254a5eb32c90011b.jpg", "393290979953461345 96/71/89/9671894649637d08e51f712e75239000.jpg",
            "445152744412618750 c7/5d/68/c75d68a4c39b9918e8e6201ef8e33e86.jpg", "200973202095118893 8a/57/b4/8a57b47ea5220ad291ea401d1702a7f9.jpg")),
        dict(kode="J3", nama="Beruang kutub", ciri="Leher panjang, kepala ramping, telapak lebar, bulu putih gading. Jantan dewasa 130–160 cm di bahu.", foto=f(
            "129689664262163335 63/68/3c/63683c76a34bacb4880e876a3b93110c.jpg", "440015826075956214 6f/c0/d9/6fc0d9a79f5dd9949537a724e0f1a71e.jpg", "642818546845320694 9a/c0/44/9ac0440ddb9e1b83c5e57cf5995944f0.jpg",
            "708331847623930348 b3/9f/8d/b39f8d0c8cae965705f611ac9bbe1c7b.jpg", "701435710750378642 5c/f9/92/5cf99230e708853d7d1fb07596654bfb.jpg")),
        dict(kode="J4", nama="Beruang perang berzirah", ciri="Badan grizzly dengan zirah, kain, dan pelana sekeluarga dengan kuda perang. Zirahnya bisa dilepas, jadi grizzly polosnya ikut didapat. Gambar ini karya seniman, hanya untuk suasana.", foto=f(
            "392939136254724071 bc/cd/22/bccd22710b8bea078a42644d084fb801.jpg", "770115605043774931 d4/c1/e5/d4c1e500d1f8fa7aa2868184ba9e91e8.jpg", "683069468499092082 48/f7/a4/48f7a4d77ea0713fa3b8128ff4bdfc18.jpg",
            "611645193123821857 cb/2c/f0/cb2cf0dd7510a1b9d26b74e695023c54.jpg")),
    ])]),
    dict(id="pose", nama="Pose", kelompok=[dict(nama="Pose dasarnya?", catatan="Pose dasar menentukan bentuk badan dan rangkanya. Gerakan ditambahkan sesudahnya.", gaya=[
        dict(kode="P1", nama="Berjalan, empat kaki", ciri="Paling serbaguna untuk game dan video. Punuk dan bobot badannya paling terlihat.", foto=f(
            "469711436156048251 ab/f6/1b/abf61bf30ce61ed5527099cca63c57c0.jpg", "348114246218989895 05/8d/54/058d54398655dfc27951c681d1d45925.jpg", "413979390728590037 61/75/8f/61758fc307b527c5c95254a1e6a0b5fa.jpg")),
        dict(kode="P2", nama="Berdiri, dua kaki", ciri="Paling gagah untuk gambar diam. Lebih sulit dipakai untuk gerakan jalan.", foto=f(
            "225531893827449357 06/48/ba/0648ba4d48363e14506e79f5916c0018.jpg", "1132373900059023841 fa/ac/fd/faacfdc94aff07e8dd80becf027caddb.jpg", "311452130455087765 a3/93/71/a393714af2d2e31dc6227678216096ba.jpg",
            "236439049186240946 e5/65/07/e565075a6e72aeaac617ec1b9c8ffc47.jpg")),
    ])]),
    dict(id="mata", nama="Mata", kelompok=[dict(nama="Mata beruangnya?", catatan="Aturan tanpa mata yang kamu sebut dulu untuk manusia. Untuk kuda kuterapkan juga, tetapi itu tafsiranku.", gaya=[
        dict(kode="T1", nama="Terpejam, tanpa bola mata", ciri="Sama seperti kuda perang.", foto=[]),
        dict(kode="T2", nama="Terbuka", ciri="Mata kecil cokelat gelap seperti beruang asli.", foto=[]),
    ])]),
]
s = open("../kendaraan_berikutnya/referensi.html", encoding="utf8").read()
a, b = s.index("  data = [{"), s.index("  semua = data.flatMap")
s = s[:a] + "  data = " + json.dumps(DATA, ensure_ascii=False) + ";\n" + s[b:]
for x, y in (("object-fit: cover; object-position: 50% 50%;", "object-fit: contain;"), ("Pilihan kendaraan berikutnya", "Pilihan beruang"), ("Kendaraan berikutnya", "Pilihan beruang"), ("Memuat daftar kendaraan", "Memuat pilihan"), ("Daftar kendaraan tidak", "Daftar pilihan tidak"),
             ("Belum ada kendaraan yang dipilih", "Belum ada yang dipilih"), ("pilihan-kendaraan", "pilihan-beruang"),
             ("Dibuat oleh buat.py. Foto dimuat dari alamat aslinya di OTO", "Dibuat oleh buat_referensi.py. Foto dimuat dari alamat aslinya di Pinterest"),
             ("const url = f => `https://imgcdn.oto.com/${f}`;", "const url = (f, w) => `https://i.pinimg.com/${w}x/${f.i}`;"), ("href = s.sumber", "href = `https://id.pinterest.com/pin/${f.p}/`")):
    assert x in s, x
    s = s.replace(x, y)
assert not re.search("kendaraan|oto\\.com", s.split("<body>")[1]), re.findall(".{30}kendaraan.{20}|.{30}oto\\.com", s)
open("referensi.html", "w", encoding="utf8").write(s)
