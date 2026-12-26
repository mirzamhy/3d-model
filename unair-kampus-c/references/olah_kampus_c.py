"""Olah data untuk masterplan Kampus C: letak pohon dari satelit dan atap limasan dari denah OSM.

Masukan : sat_unair_c_overview.jpg, satellite/zone*.jpg, osm_unair_c_full.json
Keluaran: olah_kampus_c.json, dibaca oleh models/build_unair_kampus_c.py

  pohon   [x, y, jari-jari tajuk]  kanopi hijau tua, batang digeser keluar dari badan jalan
  semak   [x, y, jari-jari]        semak dan perdu di lahan rawa sisi timur
  gedung  id OSM -> warna atap di satelit, cincin dinding, teritisan, segitiga atap limasan, dan segitiga plafon teritisan

Hanya letak dan ukuran yang disimpan. Citra satelitnya tidak dipakai sebagai tekstur.
Perlu numpy, scipy, Pillow, dan shapely >= 2.1. Jalankan: python references/olah_kampus_c.py [pratinjau.jpg]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import shapely
from shapely.geometry import MultiPolygon, Polygon

REF = Path(__file__).resolve().parent
LAT0, LON0 = -7.266296, 112.785965
M_LAT = 111320.0
M_LON = M_LAT * math.cos(math.radians(LAT0))
RES = 0.4
X0, X1, Y0, Y1 = -440.0, 440.0, -530.0, 330.0
W, H = int((X1 - X0) / RES), int((Y1 - Y0) / RES)

LEBAR_JALAN = {
    "trunk": 16.0, "primary": 14.0, "secondary": 10.5, "tertiary": 8.5, "unclassified": 7.0,
    "residential": 6.5, "service": 5.5, "pedestrian": 5.5,
}
KEMIRINGAN = 0.52
TERITISAN = 1.2


def xy(lat, lon):
    return (lon - LON0) * M_LON, (lat - LAT0) * M_LAT


def ke_px(x, y):
    return (x - X0) / RES, (Y1 - y) / RES


def ubin(lat, lon, z):
    n = 2 ** z
    r = math.radians(lat)
    return int((lon + 180) / 360 * n), int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n)


def ubin_ke_ll(px, py, z):
    n = 2 ** z * 256
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n)))), px / n * 360 - 180


def mosaik():
    kanvas = Image.new("RGB", (W, H))

    def tempel(berkas, tx, ty, z, skala=1.0):
        im = Image.open(berkas).convert("RGB")
        a = xy(*ubin_ke_ll(tx * 256, ty * 256, z))
        b = xy(*ubin_ke_ll(tx * 256 + im.width / skala, ty * 256 + im.height / skala, z))
        im = im.resize((round((b[0] - a[0]) / RES), round((a[1] - b[1]) / RES)), Image.BICUBIC)
        kanvas.paste(im, tuple(round(v) for v in ke_px(*a)))

    x0, y0 = ubin(-7.2628, 112.7810, 16)
    x1, _ = ubin(-7.2725, 112.7920, 16)
    luas = REF / "sat_unair_c_overview.jpg"
    tempel(luas, x0, y0, 16, Image.open(luas).width / ((x1 - x0 + 1) * 256))
    for nama, lat, lon in (
        ("zoneD_Workshop_AsramaPutri_Timur", -7.2668, 112.7878), ("zoneC_RSUA_ITD_FKH_RSHP_FPK", -7.2700, 112.7868),
        ("zoneA_ACC_GOR_FST_Nano_Farmasi", -7.2659, 112.7842), ("zoneB_Danau_Masjid_Rektorat_Perpus", -7.2683, 112.7842),
    ):
        cx, cy = ubin(lat, lon, 18)
        tempel(REF / "satellite" / f"{nama}.jpg", cx - 2, cy - 1, 18)
    return kanvas


def poligon_osm(elemen):
    """Semua gedung sebagai Polygon, termasuk relasi yang punya halaman dalam."""
    gedung = {}
    for e in elemen:
        t = e.get("tags", {})
        if not t.get("building"):
            continue
        if e["type"] == "way" and e.get("geometry"):
            luar = [[xy(p["lat"], p["lon"]) for p in e["geometry"]]]
            dalam = []
        elif e["type"] == "relation":
            luar = [[xy(p["lat"], p["lon"]) for p in m["geometry"]] for m in e["members"] if m.get("role") == "outer" and m.get("geometry")]
            dalam = [[xy(p["lat"], p["lon"]) for p in m["geometry"]] for m in e["members"] if m.get("role") == "inner" and m.get("geometry")]
        else:
            continue
        if not luar or len(luar[0]) < 4:
            continue
        p = Polygon(luar[0], [d for d in dalam if len(d) >= 4])
        p = p if p.is_valid else p.buffer(0)
        if isinstance(p, MultiPolygon):
            p = max(p.geoms, key=lambda q: q.area)
        if p.area > 12:
            gedung[e["id"]] = (p.simplify(0.25), t)
    return gedung


def cincin(p):
    p = shapely.geometry.polygon.orient(p)
    return [[[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]] for r in (p.exterior, *p.interiors)]


def segitiga(g):
    return [list(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(g).geoms] if not g.is_empty else []


def atap_limasan(p):
    """Limasan dari irisan bertingkat: tinggi tiap titik = jarak ke tepi teritisan x kemiringan."""
    tepi = p.buffer(TERITISAN, join_style="mitre", mitre_limit=3.0)
    batas = tepi.boundary
    lapis, d, hasil = tepi, 0.0, []
    while not lapis.is_empty and d < 14.0:
        langkah = 1.0 if d >= 2.0 else 2.0
        dalam = tepi.buffer(-(d + langkah), join_style="mitre", mitre_limit=3.0)
        for tri in segitiga(lapis.difference(dalam) if not dalam.is_empty else lapis):
            hasil.append([[round(x, 2), round(y, 2), round(batas.distance(shapely.Point(x, y)) * KEMIRINGAN, 2)] for x, y, *_ in tri])
        lapis, d = dalam, d + langkah
    plafon = [[[round(x, 2), round(y, 2)] for x, y, *_ in tri] for tri in segitiga(tepi.difference(p))]
    return tepi, hasil, plafon


def raster(daftar, isi=1):
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in daftar:
        d.polygon([ke_px(*q) for q in p.exterior.coords], fill=isi)
        for r in p.interiors:
            d.polygon([ke_px(*q) for q in r.coords], fill=0)
    return np.asarray(im) > 0


def kemas_lingkaran(topeng, r_min, r_max, rapat):
    """Isi topeng dengan lingkaran dari yang terbesar."""
    dt = nd.distance_transform_edt(topeng) * RES
    urut = np.argsort(-np.minimum(dt, r_max).ravel(), kind="stable")
    dt_r = dt.ravel()
    bebas = topeng.copy()
    rng = np.random.default_rng(7)
    hasil = []
    kandidat = urut[: int((dt_r > r_min).sum())]
    # Acak di dalam kelas jari-jari yang sama supaya tidak berbaris menurut piksel
    kelas = np.floor(np.minimum(dt_r[kandidat], r_max) / 0.7)
    kandidat = kandidat[np.lexsort((rng.random(len(kandidat)), -kelas))]
    for k in kandidat:
        j, i = divmod(int(k), W)
        if not bebas[j, i]:
            continue
        r = float(min(dt_r[k], r_max) * rng.uniform(0.86, 1.08))
        n = int(r * rapat / RES) + 1
        a, b, c, e = max(0, j - n), min(H, j + n + 1), max(0, i - n), min(W, i + n + 1)
        yy, xx = np.ogrid[a:b, c:e]
        bebas[a:b, c:e] &= (yy - j) ** 2 + (xx - i) ** 2 > (r * rapat / RES) ** 2
        hasil.append((i, j, r))
    return hasil


def main():
    elemen = json.load(open(REF / "osm_unair_c_full.json", encoding="utf8"))["elements"]
    gedung = poligon_osm(elemen)
    citra = mosaik()
    a = np.asarray(citra, float)
    r, g, b = (nd.gaussian_filter(a[..., k], 1.5) for k in range(3))
    terang = (r + g + b) / 3
    hijau = (g > r * 1.10 + 2) & (g > b * 1.08) & (terang > 22)
    tajuk = hijau & (terang < 78)
    rawa = np.zeros((H, W), bool)
    rawa[:, int((-55 - X0) / RES):] = True          # lahan rawa di timur gedung NANO dan NANI
    rawa[int((Y1 + 345) / RES):, :] = False          # koridor selatan tetap pohon

    jalan = Image.new("L", (W, H), 0)
    dj = ImageDraw.Draw(jalan)
    air = []
    for e in elemen:
        t, geo = e.get("tags", {}), e.get("geometry")
        if not geo:
            continue
        titik = [xy(p["lat"], p["lon"]) for p in geo]
        if t.get("highway") in LEBAR_JALAN:
            px = [ke_px(*q) for q in titik]
            dj.line(px, fill=1, width=int(LEBAR_JALAN[t["highway"]] / RES) + 3, joint="curve")
        elif t.get("natural") == "water" and len(titik) >= 4:
            air.append(Polygon(titik).buffer(0))
    air = [q for p in air for q in (p.geoms if isinstance(p, MultiPolygon) else [p]) if not q.is_empty]
    larang = raster([p.buffer(0.8) for p, _ in gedung.values()]) | raster([p.buffer(0.6) if p.buffer(0.6).geom_type == "Polygon" else p for p in air])
    m_jalan = np.asarray(jalan) > 0
    tajuk &= ~larang
    rapikan = lambda m, n: nd.binary_opening(nd.binary_closing(m, iterations=1), iterations=n)
    pohon_px = kemas_lingkaran(rapikan(tajuk & ~rawa, 2), 2.0, 6.4, 1.45)
    semak_px = kemas_lingkaran(rapikan(hijau & ~larang & rawa & ~m_jalan, 3), 2.2, 5.0, 2.1)

    # Batang yang jatuh di badan jalan digeser ke tepi terdekat, asal masih di bawah tajuknya sendiri
    tolak = m_jalan | larang
    jarak, (nj, ni) = nd.distance_transform_edt(tolak, return_indices=True)
    pohon = []
    for i, j, rad in pohon_px:
        if tolak[j, i]:
            if jarak[j, i] * RES > rad + 1.5:
                continue
            i, j = int(ni[j, i]), int(nj[j, i])
        pohon.append([round(X0 + (i + 0.5) * RES, 1), round(Y1 - (j + 0.5) * RES, 1), round(rad, 1)])
    semak = [[round(X0 + (i + 0.5) * RES, 1), round(Y1 - (j + 0.5) * RES, 1), round(rad * 0.75, 1)] for i, j, rad in semak_px]

    keluar = {}
    for eid, (p, t) in gedung.items():
        c = p.centroid
        if abs(c.x) > 460 or abs(c.y) > 540 or eid == 1018163501:
            continue
        # Hanya gedung kampus; permukiman di luar tetap kotak sederhana
        if not (-345 < c.x < 385 and -470 < c.y < 330) or p.area < 60:
            continue
        tepi, tri, plafon = atap_limasan(p)
        kaca = p.buffer(0.05, join_style="mitre")
        # Warna atap menentukan jenisnya: genteng jingga, seng biru, atau dak/seng terang
        isi = raster([p.buffer(-1.5) if p.buffer(-1.5).geom_type == "Polygon" and p.area > 200 else p])
        w = np.median(a[isi], axis=0) if isi.any() else np.array([128.0, 128, 128])
        warna = "genteng" if w[0] > w[2] * 1.45 else "biru" if w[2] > w[0] * 1.25 else "terang"
        keluar[str(eid)] = {"warna": warna, "nama": t.get("name", ""), "lantai": t.get("building:levels", ""), "pusat": [round(c.x, 1), round(c.y, 1)],
                            "dinding": cincin(p), "kaca": cincin(kaca), "tepi": cincin(tepi), "atap": tri, "plafon": plafon}

    data = {"sumber": "Letak pohon: tafsir Esri World Imagery. Denah: (c) kontributor OpenStreetMap, ODbL.",
            "pohon": pohon, "semak": semak, "gedung": keluar}
    json.dump(data, open(REF / "olah_kampus_c.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(f"pohon {len(pohon)}, semak {len(semak)}, gedung beratap limasan {len(keluar)}, segitiga atap {sum(len(k['atap']) for k in keluar.values())}")

    if len(sys.argv) > 1:
        d = ImageDraw.Draw(citra)
        for daftar, warna in ((semak, (255, 220, 60)), (pohon, (255, 80, 200))):
            for x, y, rad in daftar:
                u, v = ke_px(x, y)
                q = rad / RES
                d.ellipse([u - q, v - q, u + q, v + q], outline=warna)
        for k in keluar.values():
            for tri in k["atap"]:
                d.polygon([ke_px(p[0], p[1]) for p in tri], outline=(60, 230, 255))
        citra.save(sys.argv[1], quality=88)


if __name__ == "__main__":
    main()
