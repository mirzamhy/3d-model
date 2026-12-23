"""Kumpulkan foto acuan berlisensi bebas dari Wikimedia Commons.

    python models/kota/alat/ambil_refs.py [id ...]     # tanpa id = semua objek

Hasil: refs/<id>/NN.jpg + credits.json (judul, tautan, pembuat, lisensi). Aman diulang: yang sudah ada dilewati.
Batas server untuk klien tanpa kontak: 10 permintaan API per menit, jadi pencarian diberi jeda 6,7 detik.
Foto yang tidak cocok: tulis judulnya di refs/<id>/tolak.json lalu jalankan ulang.
"""
import html, io, json, queue, re, sys, threading, time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image
from daftar_refs import DAFTAR

OUT = Path(__file__).resolve().parent.parent / "refs"
UA = {"User-Agent": "RefCollector/1.0 (small offline reference collector)"}
API = "https://commons.wikimedia.org/w/api.php?"
TARGET, MAXIMUM, JEDA = 12, 15, 6.7
SKIP = re.compile(r"\b(map|peta|logo|icon|diagram|plan|flag|coat of arms|stamp|chart|graph|poster|drawing|seal|ticket|banknote)\b", re.I)
last = [0.0]


def fetch(url, tries=6):
    for n in range(tries):
        try:
            with urlopen(Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except HTTPError as e:
            if e.code not in (429, 500, 502, 503):
                raise
            time.sleep(max(float(e.headers.get("Retry-After") or 0), 6 + 6 * n))
        except OSError:
            time.sleep(3 + 3 * n)
    raise OSError("gagal: " + url[:110])


def query(source, limit=50):
    p = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 960,
         "iiextmetadatafilter": "Artist|LicenseShortName|ImageDescription"}
    if source.startswith("k:"):
        p.update(generator="categorymembers", gcmtitle="Category:" + source[2:], gcmtype="file", gcmlimit=limit)
    else:
        p.update(generator="search", gsrnamespace=6, gsrlimit=limit, gsrsearch="filetype:bitmap fileres:>900 " + source)
    for n in range(6):
        time.sleep(max(0, last[0] + JEDA - time.time()))
        last[0] = time.time()
        j = json.loads(fetch(API + urlencode(p)))
        if "error" not in j:
            return sorted(j.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0))
        time.sleep(4 + 4 * n)
    raise OSError(j["error"].get("code"))


def text(meta, key, n):
    v = re.sub(r"<[^>]+>", " ", html.unescape(str(meta.get(key, {}).get("value", ""))))
    return re.sub(r"\s+", " ", v).strip()[:n]


def load(oid):
    f = OUT / oid / "credits.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else []


def choose(oid):
    """Pilih kandidat: sedikitnya tiga pencarian berbeda supaya sudut pandangnya beragam."""
    credits, d = load(oid), OUT / oid
    tolak = d / "tolak.json"
    have = {c["title"] for c in credits} | set(json.loads(tolak.read_text("utf-8")) if tolak.exists() else [])
    need, picks, stems = MAXIMUM - len(credits), [], {}
    if len(credits) >= TARGET:
        return []
    for i, s in enumerate(DAFTAR[oid][1]):
        s, _, k = s.partition("*")
        if i >= 3 and len(picks) >= need:
            break
        try:
            pages = query(s)
        except Exception as e:
            print("  !", oid, s, e, flush=True)
            continue
        n = 0
        for p in pages:
            t, ii = p["title"], (p.get("imageinfo") or [{}])[0]
            w, h = ii.get("width", 0), ii.get("height", 1)
            stem = re.sub(r"[\d\W_]+", "", t.lower())[:26]
            if t in have or SKIP.search(t) or ii.get("mime") not in ("image/jpeg", "image/png") or not 0.55 < w / h < 2.6 or stems.get(stem, 0) >= 2:
                continue
            stems[stem] = stems.get(stem, 0) + 1
            have.add(t)
            picks.append((s, t, ii))
            n += 1
            if n >= max(5, int(k or 4)):
                break
    # selang-seling antar pencarian, supaya pemotongan di MAXIMUM tidak membuang satu sudut pandang
    groups = {}
    for p in picks:
        groups.setdefault(p[0], []).append(p)
    order = [g[i] for i in range(max(map(len, groups.values()), default=0)) for g in groups.values() if i < len(g)]
    return order[:need + 3]


def save(oid, picks):
    credits, d = load(oid), OUT / oid
    d.mkdir(parents=True, exist_ok=True)
    for s, t, ii in picks:
        if len(credits) >= MAXIMUM:
            break
        try:
            im = Image.open(io.BytesIO(fetch(ii.get("thumburl") or ii["url"]))).convert("RGB")
        except Exception as e:
            print("  !", oid, t[:60], e, flush=True)
            continue
        im.thumbnail((960, 960))
        name = f"{max((int(c['file'][:2]) for c in credits), default=0) + 1:02d}.jpg"
        im.save(d / name, quality=82)
        m = ii.get("extmetadata", {})
        credits.append({"file": name, "title": t, "url": ii["descriptionurl"], "artist": text(m, "Artist", 90), "license": text(m, "LicenseShortName", 40),
                        "description": text(m, "ImageDescription", 160), "query": s, "asli": [ii["width"], ii["height"]]})
        (d / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=1), "utf-8")
        time.sleep(0.15)
    return len(credits)


if __name__ == "__main__":
    ids, t0, q = sys.argv[1:] or list(DAFTAR), time.time(), queue.Queue()

    def worker():
        while (job := q.get()) is not None:
            n = save(*job)
            print(f"{time.time() - t0:6.0f}s {job[0]:18s} {n:3d} foto{'' if n >= 10 else '  KURANG'}", flush=True)

    ws = [threading.Thread(target=worker) for _ in range(2)]
    [w.start() for w in ws]
    for oid in ids:
        if picks := choose(oid):
            q.put((oid, picks))
    [q.put(None) for _ in ws]
    [w.join() for w in ws]
    print("SELESAI", flush=True)
