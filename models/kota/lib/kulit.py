"""kulit.py: kulit kendaraan dan kapal.

1. kisi_halus(): kerangka kotak jarang -> permukaan B-spline bikubik (sama dengan limit Catmull-Clark pada kisi teratur).
2. Kulit: permukaan padat setengah badan (x >= 0) yang dipotong mengikuti garis jendela, lampu, dan panel.
   Normal diambil dari permukaan utuh sebelum dipotong, jadi pantulan tetap menerus melewati celah.
"""
import numpy as np

from kit import Geo, satuan, sdf


def _bobot(u, n, awal, akhir):
    """Matriks bobot B-spline kubik seragam. awal/akhir: 1 cermin genap, -1 cermin ganjil, 0 jepit (lewat titik ujung)."""
    W = np.zeros((len(u), n))
    i = np.minimum(u.astype(int), n - 2)
    t = u - i
    b = np.stack([(1 - t) ** 3, 3 * t ** 3 - 6 * t ** 2 + 4, -3 * t ** 3 + 3 * t ** 2 + 3 * t + 1, t ** 3], 1) / 6
    r = np.arange(len(u))
    for k in range(4):
        j = i + k - 1
        lo, hi, ok = j < 0, j > n - 1, (j >= 0) & (j < n)
        np.add.at(W, (r[ok], j[ok]), b[ok, k])
        for m, s, e, d in ((lo, awal, 0, 1), (hi, akhir, n - 1, n - 2)):
            if m.any():
                if s:
                    np.add.at(W, (r[m], np.full(m.sum(), d)), s * b[m, k])
                else:
                    np.add.at(W, (r[m], np.full(m.sum(), e)), 2 * b[m, k])
                    np.add.at(W, (r[m], np.full(m.sum(), d)), -b[m, k])
    return W


def cuplik(C, sumbu, sel, minimal=1, maksimal=40):
    """Nilai parameter di sepanjang sumbu, tiap ruas dibagi menurut panjang terbesarnya."""
    d = np.linalg.norm(np.diff(C, axis=sumbu), axis=-1)
    pj = np.quantile(d, 0.85, axis=1 - sumbu)
    mn = np.broadcast_to(minimal, len(pj))
    k = np.clip(np.ceil(pj / sel - 0.25).astype(int), mn, maksimal)
    return np.concatenate([[0.0]] + [i + np.arange(1, n + 1) / n for i, n in enumerate(k)])


def kisi_halus(C, sel=0.03, min_u=1, min_v=1, cermin_u=(True, True), cermin_v=(False, True), su=None, sv=None):
    """C[nu, nv, 3] titik kendali setengah badan. Ujung bercermin berada di bidang x = 0."""
    C = np.asarray(C, float)
    u = cuplik(C, 0, sel, min_u) if su is None else np.asarray(su, float)
    v = cuplik(C, 1, sel, min_v) if sv is None else np.asarray(sv, float)
    P = np.empty((len(u), len(v), 3))
    for k in range(3):
        s = -1 if k == 0 else 1
        Wu = _bobot(u, C.shape[0], s * cermin_u[0], s * cermin_u[1])
        Wv = _bobot(v, C.shape[1], s * cermin_v[0], s * cermin_v[1])
        P[..., k] = Wu @ C[..., k] @ Wv.T
    return P, u, v


def normal_kisi(P, cermin_u=(True, True), cermin_v=(False, True)):
    """Normal menghadap keluar dari larik P[nu, nv, 3]; ujung bercermin memakai tetangga pantulannya."""
    def bantal(Q, a, b):
        S = np.array([-1, 1, 1])
        p = Q[1:2] * S if a else 2 * Q[:1] - Q[1:2]
        q = Q[-2:-1] * S if b else 2 * Q[-1:] - Q[-2:-1]
        return np.concatenate([p, Q, q])
    U = bantal(P, *cermin_u)
    W = bantal(P.transpose(1, 0, 2), *cermin_v).transpose(1, 0, 2)
    # normal rata-rata empat bidang sekitar (berbobot luas): tahan terhadap bidang yang menyempit
    E = np.concatenate([W[1:2] * [-1, 1, 1] if cermin_u[0] else 2 * W[:1] - W[1:2], W, W[-2:-1] * [-1, 1, 1] if cermin_u[1] else 2 * W[-1:] - W[-2:-1]])
    a, b, c, d = E[:-1, :-1], E[1:, :-1], E[1:, 1:], E[:-1, 1:]
    f = np.cross(c - a, d - b)
    n = f[:-1, :-1] + f[1:, :-1] + f[1:, 1:] + f[:-1, 1:]
    return satuan(-n)  # stasiun depan -> belakang, baris bawah -> atas


def cembung(p):
    """Selubung cembung 2D, berlawanan jarum jam."""
    p = sorted(set(map(tuple, np.round(np.asarray(p, float), 6))))
    def separuh(q):
        h = []
        for c in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (c[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (c[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(c)
        return h[:-1]
    return np.array(separuh(p) + separuh(p[::-1]))


class Kolam:
    """Titik bersama untuk semua potongan dari satu kulit."""

    def __init__(self, V, N):
        self.V, self.N = V, N


class Kulit:
    def __init__(self, kolam, L, T):
        self.p, self.L, self.T = kolam, L, T

    @classmethod
    def dari_kisi(cls, P, N=None, **k):
        N = normal_kisi(P, **k) if N is None else N
        nu, nv = P.shape[:2]
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
        F = np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1], -1).reshape(-1, 4)
        V = P.reshape(-1, 3)
        # buang bidang yang luasnya nol (kipas di garis tengah)
        a = np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]), axis=1)
        F = F[a > 1e-9]
        s = cls(Kolam(V.copy(), N.reshape(-1, 3).copy()), F.reshape(-1), np.full(len(F), 4))
        # arah bidang mengikuti normal
        n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        if (n * s.p.N[F[:, 0]]).sum() < 0:
            s.L = F[:, ::-1].reshape(-1)
        return s

    @property
    def V(self):
        return self.p.V

    def kosong(self):
        return len(self.T) == 0

    def _awal(self):
        return np.concatenate([[0], np.cumsum(self.T)[:-1]]).astype(int)

    # --- medan jarak dari garis di foto acuan
    def medan(self, poly, arah, *batas):
        """Jarak bertanda ke poligon pada proyeksi: samping (y,z), depan (x,z), atas (x,y). batas: larik jarak tambahan (irisan)."""
        V = self.p.V
        q = V[:, {"samping": [1, 2], "depan": [0, 2], "atas": [0, 1]}[arah]]
        d = sdf(q, poly)
        for b in batas:
            d = np.maximum(d, b)
        return d

    def belah(self, d, eps=2e-5):
        """Pisahkan menjadi (dalam: d<0, luar: d>0, larik bool titik yang tepat di garis potong)."""
        p, L, T = self.p, self.L, self.T
        if not len(T):
            return self, self, np.zeros(len(p.V), bool)
        d = np.where(np.abs(d) < eps, 0.0, d)
        st = self._awal()
        dl = d[L]
        mx, mn = np.maximum.reduceat(dl, st), np.minimum.reduceat(dl, st)
        dalam = mx <= 0
        luar = (mn >= 0) & ~dalam
        potong = np.nonzero(~(dalam | luar))[0]
        baru, V2, N2, I, O, nv = {}, [], [], [], [], len(p.V)
        for f in potong:
            idx = L[st[f]:st[f] + T[f]].tolist()
            a_in, a_out = [], []
            for k, a in enumerate(idx):
                b = idx[(k + 1) % len(idx)]
                da, db = d[a], d[b]
                if da <= 0:
                    a_in.append(a)
                if da >= 0:
                    a_out.append(a)
                if da * db < 0:
                    key = (a, b) if a < b else (b, a)
                    c = baru.get(key)
                    if c is None:
                        t = da / (da - db)
                        V2.append(p.V[a] * (1 - t) + p.V[b] * t)
                        N2.append(p.N[a] * (1 - t) + p.N[b] * t)
                        c = baru[key] = nv + len(V2) - 1
                    a_in.append(c)
                    a_out.append(c)
            if len(a_in) > 2:
                I.append(a_in)
            if len(a_out) > 2:
                O.append(a_out)
        if V2:
            p.V = np.vstack([p.V, V2])
            p.N = np.vstack([p.N, satuan(np.array(N2))])
        tepat = np.concatenate([d == 0, np.ones(len(V2), bool)])

        def kumpul(m, extra):
            keep = np.repeat(m, T)
            return Kulit(p, np.concatenate([L[keep], np.array([i for q in extra for i in q], int)]), np.concatenate([T[m], np.array([len(q) for q in extra], int)]))
        return kumpul(dalam, I), kumpul(luar, O), tepat

    def belah_cembung(self, daftar, masker):
        """Potong tepat menurut poligon cembung [(poly, arah)], untuk tingkat sederhana. Hanya bidang yang tersentuh yang dibelah."""
        p, ok, st = self.p, masker(self.p.V), self._awal()
        garis = [(np.array({"samping": [1, 2], "depan": [0, 2], "atas": [0, 1]}[arah]), a, satuan(b - a)) for poly, arah in daftar for q in [cembung(poly)] for a, b in zip(q, np.roll(q, -1, 0))]
        V, N, baru, I, O = [v for v in p.V], [n for n in p.N], {}, [], []
        for f in range(len(self.T)):
            isi = self.L[st[f]:st[f] + self.T[f]].tolist()
            asli, sisa = isi, []
            if all(ok[i] for i in isi):
                for ij, a, e in garis:
                    d = [-(e[0] * (V[i][ij[1]] - a[1]) - e[1] * (V[i][ij[0]] - a[0])) for i in isi]
                    if max(d) <= 1e-6:
                        continue
                    if min(d) >= -1e-6:
                        isi = []
                        break
                    m, l = [], []
                    for k, u in enumerate(isi):
                        w, du, dw = isi[(k + 1) % len(isi)], d[k], d[(k + 1) % len(isi)]
                        if du <= 1e-6:
                            m.append(u)
                        if du >= -1e-6:
                            l.append(u)
                        if (du < -1e-6 and dw > 1e-6) or (du > 1e-6 and dw < -1e-6):
                            key = (min(u, w), max(u, w), round(float(ij[0] * 9 + a[0]), 6), round(float(a[1]), 6))
                            if key not in baru:
                                t = du / (du - dw)
                                V.append(V[u] * (1 - t) + V[w] * t)
                                N.append(satuan(N[u] * (1 - t) + N[w] * t))
                                baru[key] = len(V) - 1
                            m.append(baru[key])
                            l.append(baru[key])
                    if len(l) > 2:
                        sisa.append(l)
                    isi = m
            else:
                isi = []
            if len(isi) > 2:
                I.append(isi)
                O += sisa
            else:
                O.append(asli)
        p.V, p.N = np.array(V), np.array(N)
        bentuk = lambda q: Kulit(p, np.array([i for f in q for i in f], int), np.array([len(f) for f in q], int))
        return bentuk(I), bentuk(O)

    def tepi(self, tepat):
        """Sisi batas (a, b) searah bidang yang kedua ujungnya berada di garis potong."""
        if not len(self.T):
            return np.zeros((0, 2), int)
        tepat = np.concatenate([tepat, np.zeros(len(self.p.V) - len(tepat), bool)])
        st = self._awal()
        nxt = np.arange(len(self.L)) + 1
        nxt[st + self.T - 1] = st
        a, b = self.L, self.L[nxt]
        k = np.minimum(a, b) * len(self.p.V) + np.maximum(a, b)
        _, inv, c = np.unique(k, return_inverse=True, return_counts=True)
        m = (c[inv] == 1) & tepat[a] & tepat[b] & (a != b)
        return np.stack([a[m], b[m]], 1)

    def bibir(self, g, tepat, dalam, mat, tumpul=0.0015, geser=0.0, miring=0.0):
        """Lipatan tepi: tumpul kecil lalu masuk sedalam `dalam`. miring: pergeseran mendatar dasar (rad kecil)."""
        E = self.tepi(tepat)
        if not len(E):
            return self
        p = self.p
        u, inv = np.unique(E, return_inverse=True)
        inv = inv.reshape(E.shape)
        P, N = p.V[u] + p.N[u] * geser, p.N[u]
        e = p.V[E[:, 1]] - p.V[E[:, 0]]
        o = np.cross(e, p.N[E[:, 0]])
        G = np.zeros_like(P)
        np.add.at(G, inv[:, 0], o)
        np.add.at(G, inv[:, 1], o)
        G = satuan(G)
        rings = [(P, N), (P + G * tumpul - N * tumpul, satuan(N + G)), (P + G * (tumpul + miring * dalam) - N * dalam, G)]
        k = len(u)
        V = np.vstack([r[0] for r in rings])
        Q = np.vstack([r[1] for r in rings])
        a, b = inv[:, 0], inv[:, 1]
        F = np.vstack([np.stack([b + i * k, a + i * k, a + (i + 1) * k, b + (i + 1) * k], 1) for i in range(2)])
        g.tambah(V, F, mat, nrm=Q)
        return self

    def ke(self, g, mat, geser=0.0, balik=False, kerut=0.0):
        """Tulis ke Geo, digeser sepanjang normal."""
        if self.kosong():
            return self
        u, inv = np.unique(self.L, return_inverse=True)
        V, N = self.p.V[u] + self.p.N[u] * geser, self.p.N[u]
        st = self._awal()
        if balik:
            idx = np.repeat(st + self.T - 1, self.T) - (np.arange(len(inv)) - np.repeat(st, self.T))
            inv, N = inv[idx], -N
        s = Geo()
        s.V, s.N, s.L, s.T, s.n = [V], [N], [inv.astype(int)], [self.T.copy()], len(V)
        s.M, s.U = [np.full(len(self.T), mat, object)], [np.full((len(inv), 2), np.nan)]
        g.gabung(s)
        return self

    def tambah(self, o):
        return Kulit(self.p, np.concatenate([self.L, o.L]), np.concatenate([self.T, o.T]))

    # --- operasi siap pakai
    def celah(self, g, d_fungsi, lebar, dalam, mat_bibir, mat_dasar="KT_Karet"):
        """Celah panel selebar `lebar` di sepanjang d=0. Mengembalikan (panel di dalam garis, sisa di luar)."""
        a, luar, t1 = self.belah(d_fungsi() + lebar / 2)
        a.bibir(g, t1, dalam, mat_bibir)
        cincin, luar, t2 = luar.belah(d_fungsi() - lebar / 2)
        luar.bibir(g, t2, dalam, mat_bibir)
        cincin.ke(g, mat_dasar, -dalam)
        return a, luar

    def jendela(self, g, d_fungsi, karet=0.014, dalam=0.006, mat_kaca="KT_Kaca_Mobil", mat_karet="KT_Karet", mat_bibir=None):
        """Kaca dengan bingkai karet. Mengembalikan (kaca, sisa badan)."""
        isi, luar, t = self.belah(d_fungsi())
        if mat_bibir:
            luar.bibir(g, t, dalam + 0.004, mat_bibir)
        if karet:
            kaca, ring, t2 = isi.belah(d_fungsi() + karet)
            ring.ke(g, mat_karet, -dalam * 0.45)
            ring.bibir(g, t2, dalam, mat_karet, 0.0008)
        else:
            kaca = isi
        kaca.ke(g, mat_kaca, -dalam)
        return kaca, luar
