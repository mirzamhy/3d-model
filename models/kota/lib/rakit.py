"""rakit.py: perakit kendaraan. Kulit utuh dipotong bertahap (lengkung roda, kaca, lampu, gril, plastik, celah panel) lalu dilengkapi."""
import math

import numpy as np

from kendaraan import *
from kendaraan import setir as roda_setir
from kulit import Kulit


def lengkung_roda(y, r, ra, bawah=-0.6, n=40, rata=0.0):
    a = np.radians(np.linspace(-12, 192, n))
    p = np.c_[y + ra * np.cos(a), r + ra * np.sin(a) * (1 - rata * np.sin(a) ** 8)]
    return np.vstack([p, [y - ra * 1.0, bawah], [y + ra * 1.0, bawah]])


def lekuk(P, garis, dalam=0.009, lebar=0.13, tajam=0.014, ujung=0.14, xmin=0.5):
    """Garis karakter: di bawah garis (y, z) permukaan masuk sedikit lalu kembali perlahan."""
    q = np.array(sorted(garis), float)
    y = P[..., 1]
    d = nilai([tuple(v) for v in q], y) - P[..., 2]
    m = np.clip((y - q[0, 0]) / ujung, 0, 1) * np.clip((q[-1, 0] - y) / ujung, 0, 1)
    m = m * m * (3 - 2 * m) * (P[..., 0] > xmin)
    P[..., 0] -= np.where(d > 0, dalam * (1 - np.exp(-(d / tajam) ** 2)) * np.exp(-d / lebar), 0) * m


class Rakit:
    """Badan kendaraan setengah (x >= 0) yang dipotong bertahap; hasil akhirnya dicerminkan."""

    def __init__(self, s, t, nama, cat=None, akar=None):
        if cat:
            MAT["KT_Cat"]["warna"] = cat
        MAT["KT_Cat"]["logam"] = s.get("cat_logam", 0.18)
        MAT["KT_Cat"]["kasar"] = s.get("cat_kasar", 0.18)
        MAT["KT_Cat"]["pernis"] = s.get("cat_pernis", 1.0)
        MAT["KT_Kaliper"]["warna"] = s.get("warna_kaliper", "#9aa0a6")
        self.s, self.t, self.det = s, t, t == DETAIL
        self.y_d, self.y_b, self.r = s["sumbu"][0], s["sumbu"][-1], s["roda"]["r"]
        self.tengah, self.tepi_kaca = s.get("tengah", 0.0), s.get("tepi_kaca", 0.35)
        self.akar = akar or simpul(nama, jarak_sumbu=round(self.y_d - self.y_b, 4), jejak=s["roda"]["jejak"], jari_roda=self.r, belok_maks=s.get("belok", 36), massa=s.get("massa", 1100))
        P, _ = permukaan(s, t, s.get("sel"))
        ra, self.zmin, self.sumbu = s["lengkung"], s["pinggang"]["zmin"], s.get("lengkung_di", s["sumbu"])
        if t > SEDERHANA:  # bibir lengkung roda sedikit melebar
            for y in self.sumbu:
                q = np.hypot(P[..., 1] - y, P[..., 2] - self.r)
                m = (P[..., 0] > 0.6 * P[..., 0].max()) & (P[..., 2] < self.zmin)
                P[..., 0] += np.where(m, s.get("flare", 0.012) * np.exp(-((np.maximum(q, ra) - ra) / 0.045) ** 2), 0)
            for l in s.get("lekuk", ()):
                l2 = dict(l)
                l2["dalam"] = l.get("dalam", 0.009) * (1.45 if t == DETAIL else 0.8)
                if t == DETAIL:
                    l2["tajam"] = l.get("tajam", 0.014) * 0.75
                lekuk(P, **l2)
            for f in s.get("ubah", ()):
                f(P)
        self.P = P
        self.PV = self.P.reshape(-1, 3)
        self.PN = normal_kisi(self.P).reshape(-1, 3)
        self.k = Kulit.dari_kisi(P)
        self.g, self.kaca, self.lampu, self.merah, self.sein = Geo(), Geo(), Geo(), Geo(), Geo()
        self.pintu = {}  # nama -> (badan, kaca) untuk pintu yang bisa dibuka

    def x_kulit(self, y, z):
        """Setengah lebar kulit badan di (y, z), dari profil tiap stasiun; dipakai agar kolong tidak menembus badan."""
        P = self.P if np.ptp(self.P[0, :, 2]) > np.ptp(self.P[:, 0, 2]) else self.P.transpose(1, 0, 2)
        q = []
        for k in P:
            k = k[k[:, 2] < self.zmin + 0.25]
            k = k[np.argsort(k[:, 2])]
            q.append((np.interp(z, k[:, 2], k[:, 1]), np.interp(z, k[:, 2], k[:, 0])))
        q = np.array(sorted(q))
        return float(np.interp(y, q[:, 0], q[:, 1]))

    # --- topeng arah
    V = property(lambda o: o.k.p.V)
    dep = lambda o: o.tengah + o.tepi_kaca - o.V[:, 1]
    bel = lambda o: o.V[:, 1] + o.tepi_kaca - o.tengah
    sis = lambda o, x=0.3: x - o.V[:, 0]

    def garis(self, p, r=0.03, seg=(0, 3, 6)):
        return np.asarray(p, float) if self.t == SEDERHANA or not r else bulat(p, r, seg[self.t])

    def cermin2(self, p):
        """Setengah garis (x >= 0) menjadi poligon simetris."""
        p = np.asarray(p, float)
        return np.vstack([p, p[::-1] * [-1, 1]])

    def titik(self, arah, a, b, mask=None):
        """Posisi dan normal kulit pada titik proyeksi (samping: y,z; depan/belakang: x,z; atas: x,y)."""
        V, N = (self.PV, self.PN) if mask is None else (self.V, self.k.p.N)
        ij = {"samping": (1, 2), "depan": (0, 2), "belakang": (0, 2), "atas": (0, 1)}[arah]
        ok = {
            "samping": N[:, 0] > 0.25,
            "depan": (N[:, 1] > 0.20) & (V[:, 1] > self.tengah),
            "belakang": (N[:, 1] < -0.20) & (V[:, 1] < self.tengah),
            "atas": N[:, 2] > 0.35,
        }[arah]
        if mask is not None:
            ok &= mask
        if not ok.any():
            ok = {
                "samping": N[:, 0] > 0.05,
                "depan": (N[:, 1] > 0.05) & (V[:, 1] > self.tengah),
                "belakang": (N[:, 1] < -0.05) & (V[:, 1] < self.tengah),
                "atas": N[:, 2] > 0.1,
            }[arah]
            if mask is not None:
                ok &= mask
        d = np.where(ok, np.hypot(V[:, ij[0]] - a, V[:, ij[1]] - b), 9)
        i = np.argsort(d)[:4]
        w = 1 / (d[i] + 1e-4)
        p, n = (V[i] * w[:, None]).sum(0) / w.sum(), satuan((N[i] * w[:, None]).sum(0))
        p[ij[0]], p[ij[1]] = a, b
        return p, n

    # --- tahap pemotongan
    def lengkung(self):
        for y in self.sumbu:
            ra = self.s["lengkung"]
            if not self.t:  # potongan tepat pada bidang besar, tepi lengkung tidak bergerigi
                _, self.k = self.k.belah_cembung([(lengkung_roda(y, self.r, ra, n=10), "samping")], lambda V: V[:, 0] > 0.35)
                continue
            f = self.k.medan(lengkung_roda(y, self.r, ra, n=pilih(self.t, 9, 24, 48)), "samping", self.sis(0.35))
            _, self.k, on = self.k.belah(f)
            if self.t:
                self.k.bibir(self.g, on, 0.045, "KT_Cat", 0.004)

    def jendela(self):
        s, t = self.s, self.t
        if t == SEDERHANA:
            for p in s["kaca_samping"]:
                isi, self.k = self.k.belah_cembung([(p, "samping")], lambda V: V[:, 0] > 0.3)
                isi.ke(self.kaca, "KT_Kaca_Gelap")
            for p in s.get("bukaan", ()):
                isi, self.k = self.k.belah_cembung([(p, "samping")], lambda V: V[:, 0] > 0.3)
                isi.ke(self.g, "KT_Interior")
            c = self.tengah
            for p, m in ((s.get("kaca_depan"), lambda V: V[:, 1] > c - 0.3), (s.get("kaca_belakang"), lambda V: V[:, 1] < c + 0.3)):
                if p is not None:
                    isi, self.k = self.k.belah_cembung([(self.cermin2(p), "depan")], lambda V: m(V) & (V[:, 2] > self.zmin + 0.03))
                    isi.ke(self.kaca, "KT_Kaca_Gelap")
            return
        mk = pilih(t, "KT_Kaca_Gelap", "KT_Kaca_Gelap", "KT_Kaca_Mobil")
        kw = dict(karet=pilih(t, 0, 0.012, 0.012), dalam=pilih(t, 0, 0.005, 0.006), mat_kaca=mk, mat_bibir=pilih(t, None, "KT_Cat", "KT_Cat"))
        for p in s.get("hitam", ()):  # pilar yang dihitamkan (piano black di DETAIL)
            q = self.garis(p, 0.01)
            a, self.k, _ = self.k.belah(self.k.medan(q, "samping", self.sis()))
            a.ke(self.g, "KT_Piano" if self.det else "KT_Plastik", 0.0004)
        milik = s.get("kaca_pintu", {})  # nomor jendela -> nama pintu
        for n, p in enumerate(s["kaca_samping"]):
            q = self.garis(p, s.get("r_kaca", 0.03))
            w = self.pintu.setdefault(milik[n], (Geo(), Geo()))[1] if n in milik and self.det else self.kaca
            _, self.k = self.k.jendela(w, lambda: self.k.medan(q, "samping", self.sis()), **kw)
        for p in s.get("hitam_akhir", ()):  # pita hitam mengilap di sela jendela (bus)
            a, self.k, _ = self.k.belah(self.k.medan(self.garis(p, 0.05), "samping", self.sis()))
            a.ke(self.g, "KT_Piano" if self.det else "KT_Kaca_Gelap", 0.0006)
        for p in s.get("bukaan", ()):  # lubang tanpa kaca (pintu bajaj)
            _, self.k, on = self.k.belah(self.k.medan(self.garis(p, s.get("r_bukaan", 0.05)), "samping", self.sis()))
            self.k.bibir(self.g, on, 0.03, "KT_Cat", 0.002)
        for p, m in ((s.get("kaca_depan"), self.dep), (s.get("kaca_belakang"), self.bel)):
            if p is None:
                continue
            q = self.garis(self.cermin2(p), s.get("r_kaca_depan", 0.07))
            _, self.k = self.k.jendela(self.kaca, lambda: self.k.medan(q, "depan", m(), self.zmin - 0.05 - self.V[:, 2]), **{**kw, "karet": kw["karet"] * 1.7})

    def wilayah(self, o, sis_min=0.25):
        """Medan jarak dari gabungan garis samping, depan, belakang, atau atas."""
        def f():
            d = np.full(len(self.V), -9.0)
            for arah, m in (("samping", None if sis_min is None else self.sis(sis_min)), ("depan", self.dep()), ("belakang", self.bel()), ("atas", None)):
                if arah in o:
                    p = np.asarray(o[arah], float)
                    if o.get("simetris") and arah != "samping":
                        p = self.cermin2(p)
                    q = self.garis(p, o.get("r", 0.02))
                    d = np.maximum(d, self.k.medan(q, "depan" if arah == "belakang" else arah, *([] if m is None else [m])))
            for b in o.get("batas", ()):
                d = np.maximum(d, b(self.V))
            return d
        return f

    def potong(self, o, wadah, mat):
        """Versi sederhana: wilayah cembung berwarna rata."""
        d = [(self.cermin2(o[a]) if o.get("simetris") and a != "samping" else o[a], "depan" if a == "belakang" else a) for a in ("samping", "depan", "belakang", "atas") if a in o]
        d += [(p, "samping") for p in o.get("sederhana_samping", ())]
        c = self.tengah
        m = (lambda V: V[:, 1] > c + 0.3) if "depan" in o else (lambda V: V[:, 1] < c - 0.3) if "belakang" in o else (lambda V: V[:, 0] > -1) if "atas" in o else (lambda V: V[:, 0] > 0.2)
        isi, self.k = self.k.belah_cembung(d, m)
        isi.ke(wadah, mat)

    def lampu_depan(self, o):
        if self.t == SEDERHANA:
            return self.potong(o, self.lampu, "KT_Lampu_Mati")
        f, g, t = self.wilayah(o), self.g, self.t
        isi, self.k, on = self.k.belah(f())
        self.k.bibir(g, on, 0.006, "KT_Cat")
        dl = pilih(t, 0, 0.012, 0.055)
        self.k.bibir(g, on, dl, "KT_Piano" if self.det else "KT_Plastik", geser=-0.006)
        isi.ke(g, "KT_Piano" if self.det else "KT_Plastik", -dl)
        dalam, ring, _ = isi.belah(f() + 0.02)
        ring2, _, on2 = ring.belah(-(f() + 0.008))
        drl, _, on3 = ring2.belah(o.get("drl", lambda V: V[:, 2] - 1e3)(self.V))
        drl.ke(self.lampu, "KT_LED_DRL" if self.det else "KT_Lampu", -dl * 0.35)
        if self.det:
            drl.bibir(self.lampu, self.atau(on2, on3), 0.012, "KT_LED_DRL", 0.001, geser=-dl * 0.35)
            isi.ke(self.kaca, "KT_Lensa", -0.0015)
            for idx_b, (x, z, rr) in enumerate(o.get("bola", ())):
                p, n = self.titik("depan", x, z)
                n = satuan(n * [0.35, 1, 0.3])
                q = Geo()
                q.bubut([(rr * 1.24, 0.012), (rr * 1.18, 0.020), (rr * 0.96, 0.009), (rr * 0.80, -0.012)], "KT_Krom", 28, p - n * dl * 0.72, n)
                q.gabung(Geo().bola((0, 0, 0), (rr * 0.70, rr * 0.70, rr * 0.25), "KT_LED_DRL", 16, 4, 0, 90), rangka(n).T, p - n * (dl * 0.72 + 0.006))
                q.gabung(Geo().bola((0, 0, 0), (rr * 0.88, rr * 0.88, rr * 0.56), "KT_Lensa", 22, 6, 0, 90), rangka(n).T, p - n * (dl * 0.72 - 0.002))
                self.lampu.gabung(q)
                if idx_b == 0:
                    p_s, n_s = self.titik("depan", max(0.05, x - rr * 1.85), z + rr * 0.22)
                    n_s = satuan(n_s * [0.35, 1, 0.3])
                    self.sein.kotak(p_s - n_s * (dl * 0.65), (rr * 0.58, rr * 0.35, rr * 0.42), "KT_Lampu_Sein", 0.004)
            for x, z, rr in o.get("mangkuk", ()):
                p, n = self.titik("depan", x, z)
                n = satuan(n * [0.35, 1, 0.3])
                self.lampu.bubut([(rr, 0.0), (rr * 0.8, -0.016), (rr * 0.45, -0.028), (rr * 0.22, -0.03), (rr * 0.18, 0), (0, 0.002)], "KT_Reflektor", 22, p - n * dl * 0.55, n)
                self.lampu.bola(p - n * (dl * 0.55 + 0.006), rr * 0.24, "KT_LED_DRL", 12, 5)
        else:
            dalam.ke(self.lampu, "KT_Reflektor", -dl * 0.65)
            isi.ke(self.kaca, "KT_Lensa", -0.0015)

    def atau(self, *m):
        """Gabungan larik garis potong yang panjangnya berbeda (titik bertambah tiap kali dipotong)."""
        o = np.zeros(len(self.V), bool)
        for a in m:
            o[:len(a)] |= a
        return o

    def lampu_belakang(self, o):
        if self.t == SEDERHANA:
            return self.potong(o, self.merah, "KT_Lampu_Merah")
        f, t = self.wilayah(o), self.t
        isi, self.k, on = self.k.belah(f())
        self.k.bibir(self.g, on, 0.008, "KT_Cat")
        isi.ke(self.g, "KT_Piano" if self.det else "KT_Plastik", -0.015 if self.det else -0.008)
        a, ring, _ = isi.belah(f() + 0.004)
        for pot, mat, wadah in o.get("pita", ()):  # pita sein dan lampu mundur
            b, a, _ = a.belah(pot(self.V))
            if self.det:
                c, _, on2 = b.belah(np.maximum(f() + 0.008, pot(self.V) + 0.003))
                c.ke(getattr(self, wadah), mat, -0.003)
                c.bibir(getattr(self, wadah), on2, 0.007, mat, 0.001, geser=-0.003)
            else:
                b.ke(getattr(self, wadah), mat, 0.001)
        if self.det:
            a.ke(self.merah, "KT_LED_Merah", -0.004)
            a.ke(self.kaca, "KT_Lensa_Merah", 0.0025)
            a.bibir(self.kaca, self._tepi(a), 0.009, "KT_Lensa_Merah", 0.0015, geser=0.0025)
        else:
            a.ke(self.merah, "KT_Lampu_Merah", 0.002)
            a.bibir(self.merah, self._tepi(a), 0.009, "KT_Lampu_Merah", 0.0015)

    def _tepi(self, k):
        return np.ones(len(self.V), bool)

    def gril(self, o):
        if self.t == SEDERHANA:
            return self.potong(o, self.g, "KT_Plastik")
        f, g, t = self.wilayah(o), self.g, self.t
        isi, self.k, on = self.k.belah(f())
        dl, mat = o.get("dalam", 0.045), o.get("mat", "KT_Plastik")
        if o.get("bingkai"):
            a, ring, on2 = isi.belah(f() + o.get("lebar_bingkai", 0.014))
            ring.ke(g, o["bingkai"], 0.004)
            ring.bibir(g, self.atau(on, on2), 0.012, o["bingkai"], 0.0015, geser=0.004)
            isi = a
            on = on2
        self.k.bibir(g, on, dl, mat, 0.003)
        isi.ke(g, "KT_Kisi_Gril" if self.det else "KT_Karet", -dl)
        if self.det and o.get("kabut"):
            fx, fz, fr = o["kabut"]
            fp, fn = self.titik("depan", fx, fz)
            fn = satuan(fn * [0.35, 1, 0.3])
            self.lampu.bubut([(fr * 1.25, 0.010), (fr * 1.18, 0.018), (fr * 0.94, 0.008), (fr * 0.80, -0.008)], "KT_Krom", 22, fp - fn * (dl * 0.7), fn)
            self.lampu.gabung(Geo().bola((0, 0, 0), (fr * 0.72, fr * 0.72, fr * 0.25), "KT_LED_DRL", 14, 4, 0, 90), rangka(fn).T, fp - fn * (dl * 0.7 + 0.004))
            self.kaca.gabung(Geo().bola((0, 0, 0), (fr * 0.86, fr * 0.86, fr * 0.45), "KT_Lensa", 16, 5, 0, 90), rangka(fn).T, fp - fn * (dl * 0.7 - 0.002))
        n = o.get("bilah", 0)
        if n:
            z = self.V[np.unique(isi.L), 2]
            z0, z1, h = z.min(), z.max(), o.get("tebal", 0.012)
            for i in range(n):
                zc = z0 + (z1 - z0) * (i + 1) / (n + 1)
                a, _, o1 = isi.belah(self.V[:, 2] - zc - h / 2)
                a, _, o2 = a.belah(zc - h / 2 - self.V[:, 2])
                a.ke(g, o.get("mat_bilah", mat), -0.012)
                a.bibir(g, self.atau(o1, o2), 0.022, o.get("mat_bilah", mat), 0.002, geser=-0.012)
        if o.get("tegak"):
            for i in range(-o["tegak"], o["tegak"] + 1):
                x = i * o["jarak"]
                if x < 0:
                    continue
                a, _, o1 = isi.belah(self.V[:, 0] - x - 0.003)
                a, _, o2 = a.belah(x - 0.003 - self.V[:, 0])
                a.ke(g, mat, -0.02)

    def trim(self, o):
        """Wilayah plastik hitam (bukan lubang)."""
        if self.t == SEDERHANA:
            return self.potong(o, self.g, o.get("mat", "KT_Plastik")) if o.get("sederhana", True) else None
        f = self.wilayah(o)
        a, self.k, on = self.k.belah(f())
        a.ke(self.g, o.get("mat", "KT_Plastik"), o.get("naik", 0.0) if self.t else 0)
        if self.t and o.get("naik"):
            a.bibir(self.g, on, o["naik"] + 0.004, o.get("mat", "KT_Plastik"), 0.0015, geser=o["naik"])

    def celah(self, o):
        if self.t == SEDERHANA:
            return
        if self.t == SEMI:
            if o.get("mat"):
                a, self.k, _ = self.k.belah(self.wilayah(o)())
                a.ke(self.g, o["mat"], 0.0006)
            return
        w = 0.0055
        sis_min = 0.25
        if (set(o.keys()) & {"samping", "depan", "belakang", "atas"}) == {"samping"} and not o.get("lepas") and not o.get("mat"):
            ys = [p[0] for p in o["samping"]]
            zs = [p[1] for p in o["samping"]]
            if (max(ys) > self.P[..., 1].max() - 0.02 or min(ys) < self.P[..., 1].min() + 0.02) and max(zs) < self.zmin + 0.05:
                sis_min = None
        n = o.get("lepas") if self.det else None
        g = Geo() if n else self.g
        a, b = self.k.celah(g, self.wilayah(o, sis_min=sis_min), w, 0.012, "KT_Cat", "KT_Karet")
        if n:  # panel ini menjadi pintu tersendiri: kulit luar, lapisan dalam, dan tebalnya
            pt = self.pintu.setdefault(n, (Geo(), Geo()))[0]
            a.ke(pt, o.get("mat", "KT_Cat"))
            a.ke(pt, self.s.get("mat_dalam", "KT_Interior"), -0.035, balik=True)
            a.bibir(pt, np.ones(len(self.V), bool), 0.035, "KT_Cat_Dalam", 0.0015)
            b.bibir(self.g, np.abs(self.wilayah(o)() - w / 2) < 1e-4, 0.05, "KT_Cat", 0.0015)
            self.k = b
        elif o.get("mat"):  # panel berwarna sendiri
            a.ke(self.g, o["mat"], 0.0006)
            self.k = b
        else:
            self.k = a.tambah(b)

    # --- pelengkap
    def kolong(self):
        s, g, t = self.s, self.g, self.t
        B = denah(*(s["badan"][k] for k in ("d", "b", "sisi", "lebar")))
        W, ra, z = B[:, 0].max(), s["lengkung"], s.get("z_kolong", 0.24)
        xt = s["roda"]["jejak"] / 2 - s["roda"]["lebar"] / 2 - 0.05
        yd, yb = B[0, 1] - 0.2, B[-1, 1] + 0.18
        xb, h = x_belok(s["roda"], s.get("belok", 0)), 0.05 if t else 0.12  # ruang gerak roda depan saat setir penuh
        g.balok((-xt, yb, z), (xt, self.y_d - ra, z + h), "KT_Besi_Hitam").balok((-xb, self.y_d - ra, z), (xb, yd, z + h), "KT_Besi_Hitam")
        if yd > self.y_d + ra + 0.02:
            g.balok((-xt, self.y_d + ra, z), (xt, yd, z + h), "KT_Besi_Hitam")
        for sx in (1, -1):
            ys = np.linspace(self.y_b + ra, self.y_d - ra, 7)
            tepi = [(sx * (min(self.x_kulit(v, z), self.x_kulit(v, z + h)) - (0.03 if t else 0.006)), v) for v in ys]
            g.lempeng([(sx * xt, ys[0]), *tepi, (sx * xt, ys[-1])], z, z + h, "KT_Besi_Hitam")
            for y in self.sumbu:  # rumah roda
                xi = xb if y == self.y_d else xt
                a = np.radians(np.linspace(-14, 194, pilih(t, 8, 12, 20)))
                r2 = ra + 0.004
                P = np.array([[(sx * x, y + r2 * math.cos(q), max(self.r + r2 * math.sin(q), self.P[..., 2].min() + 0.012)) for x in (max(xi + 0.02, self.x_kulit(y + r2 * math.cos(q), max(z, self.r + r2 * math.sin(q))) - 0.008), xi)] for q in a])
                g.kisi(P, "KT_Karet", balik=sx < 0)
                pts = [(sx * xi, *p[0, 1:]) for p in P]
                g.tambah(pts, [tuple(range(len(pts)))[::sx]], "KT_Karet")
                if xi != xt:  # sisi kabin dari rumah roda
                    g.kisi(P, "KT_Interior", balik=sx > 0).tambah(pts, [tuple(range(len(pts)))[::-sx]], "KT_Interior")
        if self.det:
            for y in s["sumbu"]:
                g.silinder((-xt, y, self.r), (xt, y, self.r), 0.022, "KT_Besi_Hitam", 10)
            q = kurva([(0.28, self.y_d - 0.4, z - 0.01), (0.28, 0, z - 0.012), (0.3, self.y_b + 0.4, z - 0.01), (0.42, self.y_b - 0.05, z + 0.01), (0.46, B[-1, 1] + 0.04, z - 0.008)], 6)
            g.pipa(q, 0.024, "KT_Baja", 10)
            g.silinder((0.42, self.y_b - 0.12, z + 0.01), (0.42, self.y_b - 0.42, z + 0.01), 0.075, "KT_Baja", 16, tumpul=0.015)
            # ujung knalpot krom berlubang (opsional ganda kiri-kanan)
            xk = s.get("x_knalpot", 0.46)
            xs_tip = (xk, -xk) if s.get("knalpot_ganda") else (xk,)
            y_tip = B[-1, 1] + 0.055
            z_tip = z - 0.01
            for xt_k in xs_tip:
                if xt_k < 0:
                    g.silinder((0.42, self.y_b - 0.25, z + 0.01), (xt_k, self.y_b - 0.35, z + 0.01), 0.024, "KT_Baja", 10)
                g.bubut([(0.028, 0.0), (0.035, 0.0), (0.036, 0.048), (0.033, 0.052), (0.029, 0.052), (0.029, 0.01)], "KT_Krom", 20, (xt_k, y_tip, z_tip), (0, -1, 0))
                g.silinder((xt_k, y_tip, z_tip), (xt_k, y_tip - 0.038, z_tip), 0.0285, "KT_Karet", 16)

    def interior(self):
        s, g = self.s, Geo()
        i = s["dalam"]
        z = i["lantai"]
        W = self.P[..., 0].max()
        ra, (ya, yb) = s["lengkung"], i["y"]
        if z - 0.03 < self.r * 2 + 0.03 and yb > self.y_d - ra:  # lantai dipotong mengikuti rumah roda depan
            xb, y1 = x_belok(s["roda"], s.get("belok", 0)), min(yb, self.y_d + ra)
            if ya < self.y_d - ra:
                g.balok((-W + 0.1, ya, z - 0.03), (W - 0.1, self.y_d - ra, z), "KT_Interior")
            g.balok((-xb, max(ya, self.y_d - ra), z - 0.03), (xb, y1, z), "KT_Interior")
            if yb > y1 + 0.02:
                g.balok((-W + 0.1, y1, z - 0.03), (W - 0.1, yb, z), "KT_Interior")
        else:
            g.balok((-W + 0.1, ya, z - 0.03), (W - 0.1, yb, z), "KT_Interior")
        for y, n, lb in i["jok"]:
            xs = (-0.36, 0.36) if n == 2 else (-0.45, 0, 0.45)
            for x in ([0.0] if n == 1 else xs):
                jok(g, (x * i.get("rapat", 1), y, z + i.get("naik_jok", 0)), lb, sandar=i.get("sandar", 16), tinggi=i.get("tinggi_jok", 0.55))
        # dasbor: profil samping yang disapu selebar kabin
        if "dasbor" not in i:
            return g, self.lapis_dalam()
        yd, zd, w = i["dasbor"]
        td = i.get("tebal_dasbor", 0.42)
        q = bulat([(yd - 0.02, zd - 0.42), (yd + td, zd - 0.45), (yd + td, zd + 0.02), (yd + 0.12, zd + 0.03), (yd - 0.04, zd - 0.05), (yd - 0.06, zd - 0.16)], 0.035, 3)
        g.lempeng(q, -w, w, "KT_Interior", "yz")
        g.kotak((0.33, yd + 0.02, zd + 0.03), (0.3, min(0.16, td), 0.07), "KT_Interior", 0.02)
        if self.det:
            g.kotak((0.33, yd - 0.032, zd + 0.012), (0.22, 0.010, 0.062), "KT_Layar_Panel", 0.002)
            # konsol tengah + tuas persneling
            g.balok((-0.10, yd - 0.55, z), (0.10, yd + 0.08, z + 0.24), "KT_Interior", 0.025)
            g.silinder((0.0, yd - 0.22, z + 0.22), (0.0, yd - 0.20, z + 0.35), 0.009, "KT_Krom", 8)
            g.bola((0.0, yd - 0.20, z + 0.365), 0.022, "KT_Piano", 12, 8)
            # layar infotainment berbingkai piano black
            g.kotak((0, yd - 0.050, zd - 0.055), (0.24, 0.022, 0.13), "KT_Piano", 0.010)
            g.kotak((0, yd - 0.062, zd - 0.055), (0.212, 0.008, 0.104), "KT_Layar", 0.004)
            # spion dalam di balik kaca depan
            if s.get("kaca_depan"):
                z_ws = float(s["kaca_depan"][-1][1])
                C0 = self.P[0]
                i0, i1 = int(np.argmin(C0[:, 2])), int(np.argmax(C0[:, 2])) + 1
                prof = C0[i0:i1] if i0 < i1 else C0[i1 - 1:i0 + 1][::-1]
                y_ws = float(np.interp(z_ws, prof[:, 2], prof[:, 1]))
                g.silinder((0.0, y_ws - 0.08, z_ws - 0.015), (0.0, y_ws - 0.11, z_ws - 0.075), 0.007, "KT_Plastik", 6)
                g.kotak((0.0, y_ws - 0.11, z_ws - 0.075), (0.18, 0.024, 0.052), "KT_Plastik", 0.008)
        else:
            g.kotak((0, yd - 0.05, zd - 0.06), (0.22, 0.02, 0.12), "KT_Kaca_Gelap", 0.004)
        roda_setir(g, (0.34, yd - 0.17, zd - 0.05), 0.18, i.get("miring_setir", 26), self.t)
        return g, self.lapis_dalam()

    def lapis_dalam(self):
        """Panel dalam: kulit kasar yang dibalik supaya sisi seberang tidak tampak sebagai cat."""
        s = self.s
        P, _ = permukaan(s, DETAIL, s.get("sel_dalam", 0.13))
        k0, self.k = self.k, Kulit.dari_kisi(P)
        for y in self.sumbu:
            _, self.k, _ = self.k.belah(self.k.medan(lengkung_roda(y, self.r, s["lengkung"], n=14), "samping", self.sis(0.35)))
        for p in [*s["kaca_samping"], *s.get("bukaan", ()), *[c["samping"] for c in s["celah"] if c.get("lepas") and self.det]]:
            _, self.k, _ = self.k.belah(self.k.medan(p, "samping", self.sis()))
        for p, m in ((s.get("kaca_depan"), self.dep), (s.get("kaca_belakang"), self.bel)):
            if p is not None:
                _, self.k, _ = self.k.belah(self.k.medan(self.cermin2(p), "depan", m(), self.zmin - 0.05 - self.V[:, 2]))
        q = Geo()
        self.k.ke(q, s.get("mat_dalam", "KT_Interior"), -0.03, balik=True)
        self.k = k0
        return q

    def potong_semua(self):
        """Semua potongan dan bagian kecil untuk setengah badan ini."""
        s, t = self.s, self.t
        self.lengkung()
        self.jendela()
        for nama in ("lampu_depan", "lampu_belakang", "gril", "trim", "celah"):
            for l in s.get(nama, ()):
                getattr(self, nama)(l)
        for y, z, *w in s.get("gagang", ()):
            if t:
                p, _ = self.titik("samping", y, z)
                g = self.pintu[w[0]][0] if w and self.det else self.g
                gagang(g, p, t, s.get("mat_gagang", "KT_Cat"))
        if s.get("spion"):
            spion(self.g, s["spion"][0], t, s.get("mat_spion", "KT_Cat"), s["spion"][1] if len(s["spion"]) > 1 else (0.2, 0.1, 0.135))
        if t and s.get("sein_samping"):
            p, _ = self.titik("samping", *s["sein_samping"])
            self.sein.kotak(p, (0.012, 0.055, 0.022), "KT_Lampu_Sein", 0.004)
        if t and "spoiler" in s:
            spoiler(self.g, self, **s["spoiler"], t=t)


def rakit(s, t, nama, cat=None, tambahan=None, roda=True, akar=None):
    """Bangun satu mobil lengkap. s["kiri"] = perbedaan sisi kiri. tambahan(o, g) menambah bagian simetri penuh sebelum bodi ditulis."""
    o = Rakit(s, t, nama, cat, akar)
    o.potong_semua()
    o.k.ke(o.g, "KT_Cat")
    if "kiri" in s:
        k = Rakit({**s, **s["kiri"]}, t, nama, akar=o.akar)
        k.potong_semua()
        k.k.ke(k.g, "KT_Cat")
        kiri = k
    else:
        kiri = o
    lengkap = {n: getattr(o, n).salin().gabung(getattr(kiri, n).pantul()) for n in ("g", "kaca", "lampu", "merah")}
    g = lengkap["g"]
    o.sisi_kiri, asli, o.g = kiri, o.g, g
    if s.get("kolong", True):
        o.kolong()
    for c, arah in ((s.get("pelat_depan"), 1), (s.get("pelat_belakang"), -1)):
        if c:
            if len(c) > 2:
                y = c[2]
            else:
                C0 = o.P[0] if arah > 0 else o.P[-1]
                i0, i1 = int(np.argmin(C0[:, 2])), int(np.argmax(C0[:, 2])) + 1
                prof = C0[i0:i1] if i0 < i1 else C0[i1 - 1:i0 + 1][::-1]
                y_interp = float(np.interp(c[0], prof[:, 2], prof[:, 1]))
                band = prof[(prof[:, 2] >= c[0] - 0.06) & (prof[:, 2] <= c[0] + 0.06), 1]
                if len(band):
                    y = max(y_interp, float(band.max())) if arah > 0 else min(y_interp, float(band.min()))
                else:
                    y = y_interp
            pelat(g, (0, y + arah * c[1], c[0]), arah, t, s.get("warna_pelat", "putih"), s.get("nomor", "L 1234 KT"))
    if (o.det or (t and s.get("dalam_semi"))) and "dalam" in s:
        d, q = o.interior()
        q2 = kiri.interior()[1] if kiri is not o else q
        d.gabung(q).gabung(q2.pantul())
        for f in s.get("isi_dalam", ()):
            f(d)
        objek("Interior", d, o.akar)
    if o.det:
        for a, c in s.get("wiper", ()):
            p, q = o.titik("depan", *a)[0], o.titik("depan", *c)[0]
            m = o.titik("depan", (a[0] + c[0]) / 2, (a[1] + c[1]) / 2)[0]
            penghapus(g, [p + [0, 0.02, 0.012], m + [0, 0.014, 0.012], q + [0, 0.012, 0.01]], t)
        if "antena" in s:
            y, z = s["antena"]
            if s.get("sirip"):
                fin = [(y - 0.09, z - 0.006), (y + 0.09, z - 0.006), (y + 0.045, z + 0.018), (y - 0.045, z + 0.062), (y - 0.075, z + 0.056)]
                g.lempeng(fin, -0.016, 0.016, "KT_Cat", "yz", tumpul=0.006)
            else:
                g.silinder((0, y, z), (0, y - 0.09, z + 0.17), 0.004, "KT_Plastik", 6)
                g.kotak((0, y, z), (0.03, 0.06, 0.02), "KT_Plastik", 0.006)
        if s.get("lencana_depan"):
            z_b, gaya_b, sk_b = s["lencana_depan"]
            lencana(g, o, 1, z_b, gaya_b, sk_b)
        if s.get("lencana_belakang"):
            z_b, gaya_b, sk_b = s["lencana_belakang"]
            lencana(g, o, -1, z_b, gaya_b, sk_b)
    if tambahan:
        tambahan(o)
    objek("Bodi", g.las(), o.akar, sudut=38)
    for n, x in (("Lampu_Depan", "lampu"), ("Lampu_Rem", "merah"), ("Kaca", "kaca")):
        if lengkap[x].V:
            objek(n, lengkap[x].las(), o.akar)
    for n, x in (("Sein_R", o.sein), ("Sein_L", kiri.sein.pantul() if kiri.sein.V else Geo())):
        if x.V:
            objek(n, x, o.akar)
    for h, tanda in ((o, 1), (kiri, -1)):  # pintu yang bisa dibuka
        if h is o and kiri is not o and False:
            continue
        for n, (b, kc) in h.pintu.items():
            if kiri is o and tanda < 0:
                n = n + "_L"
            gp = dict(s.get("gerak_pintu", {}).get(n, {}))
            pos = tuple(gp["poros"]) if "poros" in gp else (0, 0, 0)
            p = simpul(n, o.akar, pos=pos, **gp)
            pb = b if tanda > 0 else b.pantul()
            if "poros" in gp:
                pb = pb.salin().ubah(geser=(-pos[0], -pos[1], -pos[2]))
            objek(n + "_Panel", pb, p)
            if kc.V:
                pk = kc if tanda > 0 else kc.pantul()
                if "poros" in gp:
                    pk = pk.salin().ubah(geser=(-pos[0], -pos[1], -pos[2]))
                objek(n + "_Kaca", pk, p)
    if roda:
        r = s["roda"]
        poros = tuple((("F" if i == 0 else "R") + (str(i) if i > 1 else ""), y) for i, y in enumerate(s["sumbu"]))
        pasang_roda(o.akar, t, poros, r["jejak"], o.r, r["lebar"], r["velg"], jari=r.get("jari", 5), gaya=r.get("gaya", "ganda"), mat_velg=r.get("mat", "KT_Velg"))
    return o
