"""Siapkan folder kendaraan baru beserta alat ukur foto (disalin dari models/mercedes_amg_gt3/ukur).

python tools/mulai_kendaraan.py <nama_model> <folder_foto_asli> <folder_kerja>

folder_foto_asli : foto acuan (jpg/png/webp), nama berkas pendek tanpa spasi, mis. S1.jpg, D1.jpg
folder_kerja     : folder di luar repo; berisi l/<nama>.png (lebar 2560) dan info.json, juga hasil banding
Tidak menimpa apa pun: berhenti bila models/<nama_model> atau <folder_kerja>/l sudah ada."""
import json, sys
from pathlib import Path
from PIL import Image, ImageOps

AKAR = Path(__file__).resolve().parent.parent
ASAL = AKAR/'models'/'mercedes_amg_gt3'
LAMA = 'C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/amg/'
ALAT = ['ba.py', 'kurva.py', 'titik3.py', 'potong.py', 'dekat.py', 'tindih.py']


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    nama, foto, kerja = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]).resolve()
    tuju = AKAR/'models'/nama
    if tuju.exists() or (kerja/'l').exists():
        sys.exit(f'BERHENTI: {tuju} atau {kerja/"l"} sudah ada, tidak ditimpa.')
    if AKAR in kerja.parents or kerja == AKAR:
        sys.exit('BERHENTI: folder kerja harus di luar repo supaya foto tidak ikut ter-commit.')
    berkas = sorted(p for p in foto.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'))
    if not berkas:
        sys.exit(f'BERHENTI: tidak ada foto di {foto}')
    ganda = {p.stem for p in berkas if [q.stem for q in berkas].count(p.stem) > 1}
    buruk = [p.name for p in berkas if ' ' in p.stem or p.stem[0] in 'KI' or p.stem in ganda]
    if buruk:
        sys.exit(f'BERHENTI: ganti nama {buruk} (tanpa spasi, tidak kembar, tidak diawali K atau I karena itu tanda foto kabin).')

    (kerja/'l').mkdir(parents=True)
    info = {}
    for p in berkas:
        g = ImageOps.exif_transpose(Image.open(p)).convert('RGB')
        if g.width < 1600:
            print(f'PERINGATAN: {p.name} lebarnya hanya {g.width} px, titiknya kurang teliti')
        g = g.resize((2560, round(g.height*2560/g.width)), Image.LANCZOS)
        g.save(kerja/'l'/f'{p.stem}.png')
        info[p.stem] = dict(ukuran=list(g.size), pp=[g.width/2, g.height/2])
    (kerja/'info.json').write_text(json.dumps(info, indent=1), encoding='utf8')

    for d in ('ukur', 'data', 'parts', 'renders'):
        (tuju/d).mkdir(parents=True)
    for a in ALAT:
        s = (ASAL/'ukur'/a).read_text(encoding='utf8').replace(LAMA, kerja.as_posix()+'/')
        (tuju/'ukur'/a).write_text(s, encoding='utf8')
    (tuju/'ukur'/'titik.py').write_text(
        '"""Titik yang dibaca di foto (piksel, lebar foto 2560). Satu baris per foto: nama lalu titik x,y.\n'
        '_L/_R = sisi mobil dilihat dari kursi pengemudi, tanpa akhiran = garis tengah."""\n'
        "T = '''\n'''\n"
        'A = {}\n'
        "for b in T.strip().splitlines():\n"
        "    q = b.split(); A[q[0]] = {n: tuple(map(float, p.split(','))) for n, p in zip(q[1::2], q[2::2])}\n", encoding='utf8')
    (tuju/'ukur'/'titik2.txt').write_text('# nama  potongan x,y  potongan x,y ... (piksel potongan, lihat POT di kurva.py)\n', encoding='utf8')
    (tuju/'ukur'/'jejak.txt').write_text('# nama titik_awal_3D (|x|,s,z) ; baris berikut diawali spasi: potongan x,y x,y ...\n', encoding='utf8')
    print(f'{len(berkas)} foto siap di {kerja/"l"}\nalat ukur siap di {tuju/"ukur"}\nLangkah berikut: isi ukur/titik.py, lalu ganti tebakan khusus Mercedes di ukur/ba.py dan POT di ukur/kurva.py.')


if __name__ == '__main__':
    main()
