"""kit.py: alat pemodelan berbasis numpy untuk aset kota. Dijalankan di dalam Blender 5.2.

Geo mengumpulkan titik, bidang, material, dan UV. objek() mengubahnya jadi mesh. Satuan meter, maju = +Y, atas = +Z.
"""
import json, math
from pathlib import Path

import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

AKAR = Path(__file__).resolve().parent.parent
TEKSTUR = AKAR / "tekstur"
TAU, SEDERHANA, SEMI, DETAIL = math.tau, 0, 1, 2
NAMA_TINGKAT = ("sederhana", "semi", "detail")
AKTIF = dict(t=DETAIL, out="glb")  # tingkat & folder keluaran yang sedang dibangun; tekstur hanya dipakai di tingkat detail
NETRAL = dict(aspal=0.79, beton=0.85, plester=0.90, genteng=0.80, seng=0.86, ubin=0.84, kayu=0.80, keramik=0.92)  # rata-rata terang tekstur yang boleh diwarnai
A = lambda *v: np.array(v, float)


def pilih(t, *v):
    """Nilai menurut tingkat: pilih(t, sederhana, semi, detail)."""
    return v[min(t, len(v) - 1)]


# ------------------------------------------------------------------ material
MAT = {}


def bahan(nama, warna, kasar=0.6, logam=0.0, **k):
    """Daftarkan material. k: alpha, pijar (kekuatan emisi), pernis (clearcoat), tekstur, ubin (meter per ulangan), dua_sisi."""
    MAT[nama] = dict(warna=warna, kasar=kasar, logam=logam, **k)
    return nama


def linier(h):
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def gambar(nama, warna=True):
    im = bpy.data.images.get(nama) or bpy.data.images.load(str(TEKSTUR / nama))
    im.colorspace_settings.name = "sRGB" if warna else "Non-Color"
    return im


def material(nama):
    if nama in bpy.data.materials:
        return bpy.data.materials[nama]
    d = MAT[nama]
    m = bpy.data.materials.new(nama)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    i, rgb = b.inputs, linier(d["warna"])
    i["Base Color"].default_value = (*rgb, 1)
    i["Roughness"].default_value, i["Metallic"].default_value = d["kasar"], d["logam"]
    if d.get("alpha", 1) < 1:
        i["Alpha"].default_value = d["alpha"]
        m.surface_render_method = "BLENDED"
    if d.get("pijar"):
        i["Emission Color"].default_value, i["Emission Strength"].default_value = (*rgb, 1), d["pijar"]
    if d.get("pernis"):
        i["Coat Weight"].default_value, i["Coat Roughness"].default_value = d["pernis"], d.get("kasar_pernis", 0.02)
    m.use_backface_culling = not d.get("dua_sisi", False)
    if (t := d.get("tekstur")) and AKTIF["t"] == DETAIL:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = gambar(t + "_d.jpg" if not t.endswith((".jpg", ".png")) else t)
        if t in NETRAL:  # tekstur netral dikalikan warna material (diekspor sebagai baseColorFactor)
            x = nt.nodes.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", "MULTIPLY"
            x.inputs[0].default_value = 1.0
            q = [s for s in x.inputs if s.type == "RGBA"]
            rt = ((NETRAL[t] + 0.055) / 1.055) ** 2.4
            q[1].default_value = (*(min(1.0, c / rt) for c in rgb), 1)
            nt.links.new(n.outputs["Color"], q[0])
            nt.links.new(next(s for s in x.outputs if s.type == "RGBA"), i["Base Color"])
        else:
            nt.links.new(n.outputs["Color"], i["Base Color"])
        if d.get("potong"):
            nt.links.new(n.outputs["Alpha"], i["Alpha"])
        if d.get("pijar"):
            nt.links.new(n.outputs["Color"], i["Emission Color"])
        if (TEKSTUR / (t + "_n.jpg")).exists():
            g, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
            g.image = gambar(t + "_n.jpg", False)
            nm.inputs["Strength"].default_value = d.get("timbul", 1.0)
            nt.links.new(g.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], i["Normal"])
    return m


# ------------------------------------------------------------------ bantuan geometri
def putar(rx=0, ry=0, rz=0):
    """Matriks putar 3x3 dari derajat (urutan X, Y, Z)."""
    a, b, c = np.radians((rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def satuan(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rangka(d, atas=(0, 0, 1)):
    """Sumbu (x, y, z) dengan z sejajar d."""
    z = satuan(d)
    a = np.asarray(atas, float)
    if abs(z @ satuan(a)) > 0.98:
        a = A(1, 0, 0) if abs(z[0]) < 0.9 else A(0, 1, 0)
    x = satuan(np.cross(a, z))
    return np.array([x, np.cross(z, x), z])


def kurva(p, n=8, tutup=False):
    """Kurva halus Catmull-Rom melewati semua titik; n ruas per pasang titik."""
    p = np.asarray(p, float)
    q = np.vstack([p[-1:], p, p[:2]]) if tutup else np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.arange(n)[:, None] / n
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out if tutup else out + [p[-1:]])


def bulat(poly, r, seg=4):
    """Poligon 2D dengan sudut dibulatkan (r angka atau daftar per sudut)."""
    p, out = np.asarray(poly, float), []
    n = len(p)
    r = [r] * n if np.isscalar(r) else r
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = satuan(a - b), satuan(c - b)
        ang = math.acos(np.clip(u @ v, -1, 1))
        if r[i] <= 0 or ang > 3.1 or seg < 1:
            out.append(b)
            continue
        t = min(r[i] / math.tan(ang / 2), 0.49 * np.linalg.norm(a - b), 0.49 * np.linalg.norm(c - b))
        for k in range(seg + 1):
            f = k / seg
            out.append((b + u * t) * (1 - f) ** 2 + 2 * b * f * (1 - f) + (b + v * t) * f ** 2)
    return np.array(out)


def kotak2(w, h, cx=0, cy=0):
    return A([cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx + w / 2, cy + h / 2], [cx - w / 2, cy + h / 2])


def sdf(p, poly):
    """Jarak bertanda titik 2D ke poligon (negatif = di dalam)."""
    p, a = np.asarray(p, float), np.asarray(poly, float)
    b, d2, ins = np.roll(a, -1, 0), np.full(len(p), np.inf), np.zeros(len(p), bool)
    for u, v in zip(a, b):
        e, w = v - u, p - u
        t = np.clip((w @ e) / max(e @ e, 1e-18), 0, 1)
        d2 = np.minimum(d2, ((w - t[:, None] * e) ** 2).sum(1))
        c = (u[1] <= p[:, 1]) != (v[1] <= p[:, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            ins ^= c & (p[:, 0] < u[0] + (p[:, 1] - u[1]) * e[0] / e[1])
    return np.where(ins, -1, 1) * np.sqrt(d2)


_KOTAK = {}


def _topologi_kotak(seg):
    if seg not in _KOTAK:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2)
        if seg:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.5, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=False)
        bm.verts.index_update()
        p = np.array([v.co[:] for v in bm.verts])
        s = np.sign(p)
        _KOTAK[seg] = s, (p - s * 0.5) / 0.5 if seg else np.zeros_like(p), [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
    return _KOTAK[seg]


# ------------------------------------------------------------------ Geo
class Geo:
    """Kumpulan bidang. Setiap tambah() memakai titik sendiri; las() menyatukan titik yang berimpit."""

    def __init__(self):
        self.V, self.L, self.T, self.M, self.U, self.N, self.n = [], [], [], [], [], [], 0

    def tambah(self, V, F, mat, uv=None, nrm=None):
        V = np.asarray(V, float).reshape(-1, 3)
        if isinstance(F, np.ndarray):
            L, T = F.reshape(-1), np.full(len(F), F.shape[1])
        else:
            L, T = np.array([i for f in F for i in f], int), np.array([len(f) for f in F], int)
        if not len(T):
            return self
        self.V.append(V)
        self.L.append(L + self.n)
        self.T.append(T)
        self.M.append(np.full(len(T), mat, object) if isinstance(mat, str) else np.asarray(mat, object))
        self.U.append(np.full((len(L), 2), np.nan) if uv is None else np.asarray(uv, float).reshape(-1, 2))
        self.N.append(np.zeros_like(V) if nrm is None else np.asarray(nrm, float))
        self.n += len(V)
        return self

    def rakit(self):
        if len(self.V) > 1:
            self.V, self.L, self.T, self.M, self.U, self.N = ([np.concatenate(x)] for x in (self.V, self.L, self.T, self.M, self.U, self.N))
        return self

    def ubah(self, M=None, geser=(0, 0, 0), skala=1):
        """Putar (3x3), skala, lalu geser semua isi."""
        R = np.eye(3) if M is None else np.asarray(M, float)
        s = np.broadcast_to(np.asarray(skala, float), 3)
        if np.linalg.det(R) * np.prod(s) < 0 and self.V:  # pencerminan: urutan titik dibalik supaya muka tetap menghadap keluar
            self.balik()
            self.N = [-n for n in self.N]
        self.V = [(v * s) @ R.T + np.asarray(geser, float) for v in self.V]
        self.N = [n @ R.T for n in self.N]
        return self

    def salin(self):
        g = Geo()
        g.n = self.n
        for k in "VLTMUN":
            setattr(g, k, [x.copy() for x in getattr(self, k)])
        return g

    def gabung(self, o, M=None, geser=(0, 0, 0), skala=1):
        o = o.salin()
        o.ubah(M, geser, skala)
        self.V += o.V
        self.L += [x + self.n for x in o.L]
        self.T, self.M, self.U, self.N = self.T + o.T, self.M + o.M, self.U + o.U, self.N + o.N
        self.n += o.n
        return self

    def ulang(self, o, titik, M=None):
        """Tempatkan salinan o di banyak titik sekaligus. M: satu 3x3 atau daftar 3x3 per titik."""
        o, P = o.salin().rakit(), np.asarray(titik, float).reshape(-1, 3)
        k = len(P)
        if not k or not o.V:
            return self
        R = np.broadcast_to(np.eye(3) if M is None else np.asarray(M, float), (k, 3, 3))
        nv, V, L = len(o.V[0]), o.V[0], o.L[0]
        self.V.append((np.einsum("kij,vj->kvi", R, V) + P[:, None]).reshape(-1, 3))
        self.N.append(np.einsum("kij,vj->kvi", R, o.N[0]).reshape(-1, 3))
        Q, UU = np.tile(L, (k, 1)), np.tile(o.U[0], (k, 1, 1))
        cer = np.linalg.det(R) < 0
        if cer.any():  # tempat yang tercermin: balik urutan titik tiap muka
            T0 = o.T[0]
            st = np.concatenate([[0], np.cumsum(T0)[:-1]])
            idx = np.repeat(st + T0 - 1, T0) - (np.arange(len(L)) - np.repeat(st, T0))
            Q[cer], UU[cer] = L[idx], o.U[0][idx]
        self.L.append((Q + np.arange(k)[:, None] * nv).reshape(-1) + self.n)
        self.T.append(np.tile(o.T[0], k))
        self.M.append(np.tile(o.M[0], k))
        self.U.append(UU.reshape(-1, 2))
        self.n += nv * k
        return self

    def cermin(self, sumbu=0):
        """Tambahkan cerminan seluruh isi terhadap bidang x=0 (atau sumbu lain)."""
        if not self.V:
            return self
        o = self.salin().rakit()
        s = np.ones(3)
        s[sumbu] = -1
        V, L, T, U = o.V[0] * s, o.L[0], o.T[0], o.U[0]
        st = np.concatenate([[0], np.cumsum(T)[:-1]])
        idx = np.repeat(st + T - 1, T) - (np.arange(len(L)) - np.repeat(st, T))
        self.V.append(V)
        self.L.append(L[idx] + self.n)
        self.T.append(T)
        self.M.append(o.M[0])
        self.U.append(U[idx])
        self.N.append(o.N[0] * s)
        self.n += len(V)
        return self

    def pantul(self, sumbu=0):
        """Salinan cermin saja (tanpa aslinya)."""
        o, s = self.salin().rakit(), np.ones(3)
        if not o.V:
            return o
        s[sumbu] = -1
        o.balik()
        o.V[0], o.N[0] = o.V[0] * s, -o.N[0] * s
        return o

    # --- bentuk dasar
    def kotak(self, c, s, mat, r=0.0, seg=1, R=None, lancip=None):
        """Balok di pusat c ukuran s, tepi ditumpulkan sebesar r. lancip=(sx, sy) mengecilkan sisi atas."""
        s = np.asarray(s, float)
        r = min(r, 0.49 * s.min())
        S, D, F = _topologi_kotak(seg if r > 0 else 0)
        V = S * (s / 2 - r) + D * r
        if lancip:
            f = (V[:, 2] / s[2] + 0.5)[:, None]
            V[:, :2] *= 1 + f * (np.asarray(lancip, float) - 1)
        if R is not None:
            V = V @ (putar(*R) if np.ndim(R) == 1 else R).T
        return self.tambah(V + np.asarray(c, float), F, mat)

    def balok(self, a, b, mat, r=0.0, seg=1):
        """Balok dari sudut a ke sudut b."""
        a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
        return self.kotak((a + b) / 2, b - a, mat, r, seg)

    def batang(self, a, b, lebar, tebal, mat, r=0.0, seg=1, atas=(0, 0, 1)):
        """Balok panjang dari titik a ke b, lebar x tebal."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        R = rangka(b - a, atas).T
        return self.kotak((a + b) / 2, (lebar, tebal, np.linalg.norm(b - a)), mat, r, seg, R)

    def silinder(self, a, b, r, mat, n=16, r2=None, tumpul=0.0, tutup=True, seg=1):
        a, b = np.asarray(a, float), np.asarray(b, float)
        h, r2 = np.linalg.norm(b - a), r if r2 is None else r2
        if tumpul:
            k = np.linspace(0, math.pi / 2, seg + 1)
            p = [(r - tumpul * (1 - math.sin(x)), tumpul * (1 - math.cos(x))) for x in k] + [(r2 - tumpul * (1 - math.cos(x)), h - tumpul * (1 - math.sin(x))) for x in k]
        else:
            p = [(r, 0), (r2, h)]
        if tutup:
            p = [(0, 0), *p, (0, h)]
        return self.bubut(p, mat, n, a, b - a)

    def bubut(self, profil, mat, n=16, pusat=(0, 0, 0), sumbu=(0, 0, 1), busur=None, uv=None, ulang_u=1.0):
        """Putar profil [(jari-jari, tinggi[, material])] mengelilingi sumbu."""
        prof = [(p[0], p[1]) for p in profil]
        mats = [p[2] if len(p) > 2 else mat for p in profil]
        X = rangka(sumbu)
        t = np.linspace(0, TAU, n, endpoint=False) if busur is None else np.linspace(*np.radians(busur), n + 1)
        m, V, F, M, baris = len(t), [], [], [], []
        dirs = np.cos(t)[:, None] * X[0] + np.sin(t)[:, None] * X[1]
        k = 0
        for r, z in prof:
            if r < 1e-7:
                V.append(X[2][None] * z)
                baris.append((k, 1))
                k += 1
            else:
                V.append(dirs * r + X[2] * z)
                baris.append((k, m))
                k += m
        ruas = m if busur is None else m - 1
        U = [] if uv else None
        if uv == "putar":
            ds = np.hypot(np.diff([p[0] for p in prof]), np.diff([p[1] for p in prof])) if len(prof) > 1 else np.zeros(0)
            vp = np.concatenate([[0.0], np.cumsum(ds)])
            vp = vp / max(float(vp[-1]), 1e-9)
        elif uv == "sisi":
            rmax = max((p[0] for p in prof), default=1.0) or 1.0

            def uv_pt(rr, jj):
                if rr < 1e-7:
                    return (0.5, 0.5)
                ang = t[jj % m]
                return (0.5 + 0.5 * math.cos(ang) * rr / rmax, 0.5 + 0.5 * math.sin(ang) * rr / rmax)
        for i in range(len(prof) - 1):
            (a, na), (b, nb) = baris[i], baris[i + 1]
            for j in range(ruas):
                j2 = (j + 1) % m
                if na == 1 and nb == 1:
                    continue
                if na == 1:
                    F.append((a, b + j2, b + j)) if prof[i + 1][1] >= prof[i][1] and i == 0 and False else F.append((a, b + j2, b + j))
                    if uv == "putar":
                        u0, u1 = (j / ruas) * ulang_u, ((j + 1) / ruas) * ulang_u
                        U += [((u0 + u1) * 0.5, vp[i]), (u1, vp[i + 1]), (u0, vp[i + 1])]
                    elif uv == "sisi":
                        U += [(0.5, 0.5), uv_pt(prof[i + 1][0], j2), uv_pt(prof[i + 1][0], j)]
                elif nb == 1:
                    F.append((a + j, a + j2, b))
                    if uv == "putar":
                        u0, u1 = (j / ruas) * ulang_u, ((j + 1) / ruas) * ulang_u
                        U += [(u0, vp[i]), (u1, vp[i]), ((u0 + u1) * 0.5, vp[i + 1])]
                    elif uv == "sisi":
                        U += [uv_pt(prof[i][0], j), uv_pt(prof[i][0], j2), (0.5, 0.5)]
                else:
                    F.append((a + j, a + j2, b + j2, b + j))
                    if uv == "putar":
                        u0, u1 = (j / ruas) * ulang_u, ((j + 1) / ruas) * ulang_u
                        U += [(u0, vp[i]), (u1, vp[i]), (u1, vp[i + 1]), (u0, vp[i + 1])]
                    elif uv == "sisi":
                        U += [uv_pt(prof[i][0], j), uv_pt(prof[i][0], j2), uv_pt(prof[i + 1][0], j2), uv_pt(prof[i + 1][0], j)]
                M.append(mats[i])
        return self.tambah(np.vstack(V) + np.asarray(pusat, float), F, M, uv=U)

    def pipa(self, titik, r, mat, n=8, tutup=False, ujung=True, atas=(0, 0, 1)):
        """Pipa mengikuti titik-titik; r angka atau daftar per titik."""
        lingkar = [(math.cos(x), math.sin(x)) for x in np.linspace(0, TAU, n, endpoint=False)]
        return self.sapu(lingkar, titik, mat, r, tutup, ujung, atas)

    def sapu(self, profil, titik, mat, skala=1.0, tutup=False, ujung=True, atas=(0, 0, 1), tegak=False):
        """Sapukan profil 2D tertutup di sepanjang titik. tegak=True: sumbu y profil selalu mengikuti `atas`."""
        p, q = np.asarray(titik, float), np.asarray(profil, float)
        n, m = len(p), len(q)
        s = np.broadcast_to(np.asarray(skala, float), n) if np.ndim(skala) < 2 else None
        d = satuan(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if tutup else satuan(np.gradient(p, axis=0)) if n > 2 else np.tile(satuan(p[-1] - p[0]), (n, 1))
        if not tutup and n > 2:
            e = satuan(np.diff(p, axis=0))
            d[0], d[-1] = e[0], e[-1]
            d[1:-1] = satuan(e[:-1] + e[1:])
        X = np.empty((n, 2, 3))
        X[0] = rangka(d[0], atas)[:2]
        for i in range(n):
            if tegak:
                x = satuan(np.cross(d[i], atas))
                X[i] = x, np.cross(x, d[i])
            elif i:
                x = X[i - 1][0] - d[i] * (X[i - 1][0] @ d[i])
                x = satuan(x)
                X[i] = x, np.cross(d[i], x)
        k = np.ones(n)  # lebar tikungan (mitra)
        e = satuan(np.diff(np.vstack([p, p[:1]]) if tutup else p, axis=0))
        for i in range(0 if tutup else 1, n if tutup else n - 1):
            k[i] = 1 / max(0.35, abs(e[i - 1] @ d[i]))
        W = q[None, :, :] * (s[:, None, None] if s is not None else np.asarray(skala, float)[:, None, :])
        V = p[:, None] + (W[..., :1] * k[:, None, None]) * X[:, None, 0] + W[..., 1:] * X[:, None, 1]
        i, j = np.meshgrid(np.arange(n if tutup else n - 1), np.arange(m), indexing="ij")
        i2, j2 = (i + 1) % n, (j + 1) % m
        F = [tuple(f) for f in np.stack([i * m + j, i * m + j2, i2 * m + j2, i2 * m + j], -1).reshape(-1, 4)]
        if ujung and not tutup:
            F += [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
        luas = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        if luas * (np.cross(X[0, 0], X[0, 1]) @ d[0]) < 0:  # profil searah jarum jam atau tegak=True: muka tetap menghadap keluar
            F = [f[::-1] for f in F]
        return self.tambah(V.reshape(-1, 3), F, mat)

    def lempeng(self, poly, z0, z1, mat, bidang="xy", lubang=(), tumpul=0.0, mat_sisi=None):
        """Ekstrusi poligon 2D (berlawanan jarum jam) dari z0 ke z1. bidang: xy (tebal z), xz (tebal y), yz (tebal x)."""
        poly = np.asarray(poly, float)
        luas = lambda q: 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        if luas(poly) < 0:
            poly = poly[::-1]
        lb = [np.asarray(q, float) for q in lubang]
        lb = [q[::-1] if luas(q) > 0 else q for q in lb]
        P = {"xy": lambda q, z: np.c_[q, np.full(len(q), z)], "xz": lambda q, z: np.c_[q[:, 0], np.full(len(q), z), q[:, 1]],
             "yz": lambda q, z: np.c_[np.full(len(q), z), q]}[bidang]
        balik = (bidang == "xz") ^ (z1 < z0)
        g = Geo()

        def tutup(q, h, z, naik):
            loop = [q, *h]
            v = np.vstack(loop)
            tri = [tuple(range(len(q)))] if not h else [tuple(t) for t in tessellate_polygon([[Vector((*x, 0)) for x in l] for l in loop])]
            if h:
                a = v[[t[0] for t in tri]], v[[t[1] for t in tri]], v[[t[2] for t in tri]]
                s = (a[1][:, 0] - a[0][:, 0]) * (a[2][:, 1] - a[0][:, 1]) - (a[1][:, 1] - a[0][:, 1]) * (a[2][:, 0] - a[0][:, 0])
                tri = [t if x > 0 else t[::-1] for t, x in zip(tri, s)]
            g.tambah(P(v, z), tri if naik else [t[::-1] for t in tri], mat)

        def cincin(a, za, b, zb, m):
            k = len(a)
            i = np.arange(k)
            j = (i + 1) % k
            g.tambah(np.vstack([P(a, za), P(b, zb)]), np.stack([i, j, j + k, i + k], 1), m)

        ms, sg = mat_sisi or mat, 1 if z1 > z0 else -1
        if tumpul:
            e1 = satuan(poly - np.roll(poly, 1, 0))
            e2 = satuan(np.roll(poly, -1, 0) - poly)
            nn = satuan(np.c_[-(e1 + e2)[:, 1], (e1 + e2)[:, 0]])
            dalam = poly + nn * tumpul / np.maximum(0.4, np.abs((e1 * satuan(e1 + e2)).sum(1)))[:, None]
            tutup(dalam, lb, z0, False)
            cincin(dalam, z0, poly, z0 + sg * tumpul, ms)
            cincin(poly, z0 + sg * tumpul, poly, z1 - sg * tumpul, ms)
            cincin(poly, z1 - sg * tumpul, dalam, z1, ms)
            tutup(dalam, lb, z1, True)
        else:
            tutup(poly, lb, z0, False)
            cincin(poly, z0, poly, z1, ms)
            tutup(poly, lb, z1, True)
        for q in lb:
            cincin(q, z0, q, z1, ms)
        if balik:
            g = g.balik()
        return self.gabung(g)

    def balik(self):
        """Balik arah semua bidang."""
        o = self.rakit()
        if o.V:
            T, L = o.T[0], o.L[0]
            st = np.concatenate([[0], np.cumsum(T)[:-1]])
            idx = np.repeat(st + T - 1, T) - (np.arange(len(L)) - np.repeat(st, T))
            o.L[0], o.U[0], o.N[0] = L[idx], o.U[0][idx], -o.N[0]
        return self

    def bidang(self, a, b, c, d, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        """Satu segi empat a-b-c-d (berlawanan jarum jam dilihat dari depan). uv=None: UV otomatis meter."""
        return self.tambah([a, b, c, d], [(0, 1, 2, 3)], mat, uv)

    def kisi(self, P, mat, tutup_u=False, tutup_v=False, balik=False, uv=None):
        """Permukaan dari larik titik P[nu, nv, 3]."""
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        i, j = np.meshgrid(np.arange(nu if tutup_u else nu - 1), np.arange(nv if tutup_v else nv - 1), indexing="ij")
        i2, j2 = (i + 1) % nu, (j + 1) % nv
        F = np.stack([i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2], -1).reshape(-1, 4)
        if balik:
            F = F[:, ::-1]
        U = None if uv is None else np.asarray(uv, float).reshape(-1, 2)[F.reshape(-1)]
        return self.tambah(P.reshape(-1, 3), F, mat, U)

    def bola(self, c, r, mat, n=16, m=8, dari=-90, ke=90):
        """Bola atau potongan bola (lintang derajat). r angka atau (rx, ry, rz)."""
        t = np.radians(np.linspace(dari, ke, m + 1))
        g = Geo().bubut([(max(0, math.cos(x)), math.sin(x)) for x in t], mat, n)
        return self.gabung(g, geser=c, skala=r)

    def tulisan(self, teks, c, tinggi, mat, tebal=0.02, arah="xz", tebal_huruf=0.0, lebar_maks=None, R=None, res=2):
        """Huruf timbul (font bawaan Blender, lisensi bebas), berpusat di c. arah xz: dibaca dari sisi -Y."""
        cu = bpy.data.curves.new("huruf", "FONT")
        cu.body, cu.size, cu.extrude, cu.offset, cu.resolution_u = teks, 1.0, 0.0, tebal_huruf, res
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        ob = bpy.data.objects.new("huruf", cu)
        bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts[:], edges=bm.edges[:])
        V = np.array([v.co[:] for v in bm.verts])
        bm.verts.index_update()
        F = [[v.index for v in f.verts] for f in bm.faces]
        tepi = [[(l.vert.index, l.link_loop_next.vert.index) for l in e.link_loops][0] for e in bm.edges if len(e.link_loops) == 1]
        bm.free()
        ob.evaluated_get(dg).to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        if not len(V):
            return self
        mn, mx = V.min(0), V.max(0)
        s = tinggi / max(mx[1] - mn[1], 1e-6)
        if lebar_maks:
            s = min(s, lebar_maks / (mx[0] - mn[0]))
        V = (V - (mn + mx) / 2) * s
        n = len(V)
        g = Geo()
        atas_, bawah = V.copy(), V.copy()
        atas_[:, 2], bawah[:, 2] = tebal, 0
        g.tambah(np.vstack([atas_, bawah]), F + [(b + n, a + n, a, b)[::-1] for a, b in tepi], mat)
        B = {"xz": A([1, 0, 0], [0, 0, -1], [0, 1, 0]), "xy": np.eye(3), "yz": A([0, 0, 1], [1, 0, 0], [0, 1, 0]), "-xz": A([-1, 0, 0], [0, 0, 1], [0, 1, 0]), "-yz": A([0, 0, -1], [-1, 0, 0], [0, 1, 0])}[arah]
        g.ubah(B)
        if R is not None:
            g.ubah(putar(*R))
        return self.gabung(g, geser=c)

    # --- keluaran
    def las(self, jarak=1e-5):
        """Satukan titik yang berimpit (supaya normal menerus)."""
        self.rakit()
        if not self.V:
            return self
        k = np.round(self.V[0] / jarak).astype(np.int64)
        _, satu, balik = np.unique(k, axis=0, return_index=True, return_inverse=True)
        N = np.zeros((len(satu), 3))
        np.add.at(N, balik.ravel(), self.N[0])
        l = np.linalg.norm(N, axis=1, keepdims=True)
        self.V, self.L, self.N = [self.V[0][satu]], [balik.ravel()[self.L[0]]], [np.where(l > 1e-6, N / np.maximum(l, 1e-9), 0)]
        self.n = len(satu)
        return self

    @property
    def segitiga(self):
        return int(sum((t - 2).sum() for t in self.T))

    def batas(self):
        v = np.vstack(self.V)
        return v.min(0), v.max(0)


def mesh(nama, g, sudut=35.0):
    g.rakit()
    V, L, T, M, U, N = g.V[0], g.L[0], g.T[0], g.M[0], g.U[0], g.N[0]
    me = bpy.data.meshes.new(nama)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(L))
    me.loops.foreach_set("vertex_index", L.astype(np.int32))
    st = np.concatenate([[0], np.cumsum(T)[:-1]])
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", st.astype(np.int32))
    nama_mat, mi = np.unique(M.astype(str), return_inverse=True)
    for x in nama_mat:
        me.materials.append(material(x))
    me.polygons.foreach_set("material_index", mi.astype(np.int32))
    # UV otomatis: proyeksi kotak dalam meter, dibagi ukuran ubin material
    kosong = np.isnan(U[:, 0])
    if kosong.any():
        f = np.repeat(np.arange(len(T)), T)
        a, b, c = V[L[st]], V[L[st + 1]], V[L[st + 2]]
        nf = np.abs(np.cross(b - a, c - a))
        s = np.argmax(nf + [0, 0, 1e-9], 1)[f]
        P = V[L]
        ubin = np.array([MAT[x].get("ubin", 1.0) for x in nama_mat])[mi][f][:, None]
        q = np.where((s == 2)[:, None], P[:, [0, 1]], np.where((s == 1)[:, None], P[:, [0, 2]], P[:, [1, 2]])) / ubin
        U = np.where(kosong[:, None], q, U)
    if AKTIF["t"] == DETAIL and any(MAT[x].get("tekstur") for x in nama_mat):
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sudut))
    if (np.abs(N).sum(1) > 0).any():
        # titik ber-normal sendiri (kulit) memakai normalnya; sisanya normal pecah biasa supaya kotak tetap tegas
        vi = np.empty(len(me.loops), np.int32)  # validate() bisa membuang bidang nol, jadi indeks dibaca ulang
        me.loops.foreach_get("vertex_index", vi)
        q = np.empty(len(vi) * 3, np.float32)
        me.corner_normals.foreach_get("vector", q)
        q, n = q.reshape(-1, 3), N[vi]
        me.normals_split_custom_set(np.where((np.abs(n).sum(1) > 0)[:, None], n, q).astype(np.float32))
        me["_normal"] = 1
    return me


def objek(nama, g, induk=None, pos=(0, 0, 0), rot=None, sudut=35.0, timbang=True, **sifat):
    """Buat objek dari Geo (atau mesh yang sudah ada, untuk dipakai bersama)."""
    me = g if isinstance(g, bpy.types.Mesh) else mesh(nama, g, sudut)
    ob = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = induk, pos
    if rot is not None:
        ob.rotation_euler = [math.radians(x) for x in rot]
    if timbang and "_normal" not in me and me.users == 1:
        w = ob.modifiers.new("normal", "WEIGHTED_NORMAL")
        w.keep_sharp, w.weight, w.mode = True, 60, "FACE_AREA_WITH_ANGLE"
    for k, v in sifat.items():
        ob[k] = v
    return ob


def simpul(nama, induk=None, pos=(0, 0, 0), rot=None, **sifat):
    """Titik kosong sebagai poros atau induk."""
    ob = bpy.data.objects.new(nama, None)
    ob.empty_display_size = 0.1
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = induk, pos
    if rot is not None:
        ob.rotation_euler = [math.radians(x) for x in rot]
    for k, v in sifat.items():
        ob[k] = v
    return ob


def bersih():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def rata_tanah():
    """Titik yang sedikit menembus tanah (ujung batang miring) diratakan ke z = 0. Hanya objek statis tanpa putaran atau skala."""
    lewati_awalan = ("Wheel_", "Roda_", "Baling", "Kemudi", "Pintu_", "Palang_", "Spreader", "Boom", "Garpu")
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.name.startswith(lewati_awalan) or "gerak" in ob.keys() or ob.data.users > 1:
            continue
        W = np.array(ob.matrix_world)
        if not np.allclose(W[:3, :3], np.eye(3), atol=1e-6):
            continue
        v = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", v)
        z = v[2::3] + W[2, 3]
        if -0.15 < z.min() < -1e-6:
            v[2::3] = np.maximum(z, 0) - W[2, 3]
            ob.data.vertices.foreach_set("co", v)
            ob.data.update()


def simpan(kategori, nama, tingkat, **catatan):
    """Ekspor seluruh adegan ke GLB dan kembalikan ringkasannya."""
    f = AKAR / AKTIF.get("out", "glb") / kategori / f"{nama}_{NAMA_TINGKAT[tingkat]}.glb"
    f.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.view_layer.update()
    rata_tanah()
    dg = bpy.context.evaluated_depsgraph_get()
    mn, mx, tri, mesh_n = np.full(3, 1e9), np.full(3, -1e9), 0, 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        v = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", v)
        w = np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)] @ np.array(ob.matrix_world).T
        mn, mx = np.minimum(mn, w[:, :3].min(0)), np.maximum(mx, w[:, :3].max(0))
        tri += sum(len(p.vertices) - 2 for p in ob.data.polygons) if len(ob.data.polygons) < 2000 else len(ob.data.loops) - 2 * len(ob.data.polygons)
        mesh_n += 1
    bpy.ops.export_scene.gltf(filepath=str(f), export_format="GLB", export_yup=True, export_apply=True, export_extras=True, export_animations=False,
                              export_image_format="AUTO", export_cameras=False, export_lights=False, export_tangents=False)
    return dict(kategori=kategori, nama=nama, tingkat=NAMA_TINGKAT[tingkat], segitiga=tri, mesh=mesh_n, material=len([m for m in bpy.data.materials if m.users]),
                ukuran=[round(float(x), 3) for x in mx - mn], min=[round(float(x), 4) for x in mn], maks=[round(float(x), 4) for x in mx], kb=f.stat().st_size // 1024, **catatan)
