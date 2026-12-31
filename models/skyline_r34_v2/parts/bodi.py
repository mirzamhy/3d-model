"""Panel kulit bodi utama Class-A Nissan Skyline GT-R (BNR34 V-Spec):
Kap Mesin, Spatbor Depan Blister, Pintu + Handle, Side Skirt, Bodi Belakang Blister + Tutup Bensin,
Atap + Rel Hitam, Pilar A/B/C + Backing Kabin, Bagasi + Panel Lampu Belakang."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from . import common, bentuk as G
from .common import B, HALF_WB, WB
from .dasar import jadi
from .kulit import Halus, kulit, jatuh, gab

def _grid_mesh(nama, pts_work, mat, *, cermin=True, flip=False, rim_depth=0.012, rim_in=0.0018, rim_edges=(True, True, True, True)):
    """Bangun panel bodi all-quad Class-A dari grid 3D (nu, nv, 3) koordinat kerja (x, s, z)
    dengan normal halus, lipatan tepi pelat (rolled sheet-metal hem), & las tengah otomatis."""
    P = np.asarray(pts_work, float)
    nu, nv = P.shape[:2]
    # Hitung normal permukaan analitik dari beda hingga grid
    du = np.zeros_like(P); dv = np.zeros_like(P)
    du[1:-1] = P[2:] - P[:-2]; du[0] = P[1] - P[0]; du[-1] = P[-1] - P[-2]
    dv[:, 1:-1] = P[:, 2:] - P[:, :-2]; dv[:, 0] = P[:, 1] - P[:, 0]; dv[:, -1] = P[:, -1] - P[:, -2]
    N = np.cross(du, dv)
    nlen = np.linalg.norm(N, axis=2, keepdims=True)
    N = N / np.maximum(nlen, 1e-9)
    if flip:
        N = -N

    bm = bmesh.new()
    nl = bm.verts.layers.float_vector.new('nf')
    V = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            x, s, z = P[i, j]
            nx, ns, nz = N[i, j]
            if abs(x) < 1e-4:
                x = 0.0; nx = 0.0
            v = bm.verts.new((x, HALF_WB - s, z))
            nvec = Vector((nx, -ns, nz))
            v[nl] = nvec.normalized() if nvec.length > 1e-6 else Vector((0, 0, 1))
            V[i][j] = v

    for i in range(nu - 1):
        for j in range(nv - 1):
            q = (V[i][j], V[i+1][j], V[i+1][j+1], V[i][j+1])
            try:
                bm.faces.new(q[::-1] if flip else q)
            except ValueError:
                pass

    # Lipatan tepi pelat ke dalam (hem) pada sisi yang diminta: (i=0, i=-1, j=0, j=-1)
    if rim_depth > 0:
        borders = []
        if rim_edges[0]: borders.append([V[0][j] for j in range(nv)])
        if rim_edges[1]: borders.append([V[-1][j] for j in range(nv - 1, -1, -1)])
        if rim_edges[2]: borders.append([V[i][0] for i in range(nu - 1, -1, -1)])
        if rim_edges[3]: borders.append([V[i][-1] for i in range(nu)])
        for seq in borders:
            # Skip centerline edge x=0
            if all(abs(v.co.x) < 1e-4 for v in seq):
                continue
            r_mid = []; r_in = []
            for v in seq:
                nv_ = v[nl]
                w1 = bm.verts.new(v.co - nv_ * rim_in)
                w1[nl] = nv_
                w2 = bm.verts.new(v.co - nv_ * (rim_in + rim_depth))
                w2[nl] = -nv_
                r_mid.append(w1); r_in.append(w2)
            for k in range(len(seq) - 1):
                for a0, a1, b0, b1 in ((seq[k], seq[k+1], r_mid[k], r_mid[k+1]), (r_mid[k], r_mid[k+1], r_in[k], r_in[k+1])):
                    try:
                        bm.faces.new((a0, b0, b1, a1) if not flip else (a0, a1, b1, b0))
                    except ValueError:
                        pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Pastikan orientasi face cocok dengan rata-rata normal analitik
    bm.normal_update()
    dot_sum = sum(f.normal.dot(f.verts[0][nl]) for f in bm.faces)
    if dot_sum < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)

    ob = jadi(nama, bm, mat, cermin=cermin, sudut=48.0)
    return ob

def _kap_mesin():
    """Kap mesin OEM BNR34 (identik dengan pilot Class-A yang lolos uji 6 foto & zebra)."""
    K = G.kurva_kap()
    kapDg, kapDl, kapS, kapB, kapC, kapK = (
        K['kapDg'], K['kapDl'], K['kapS'], K['kapB'], K['kapC'], K['kapK']
    )
    P_all, W_all = gab(
        (kapDg, 4e-4), (kapDl, 4e-4), (kapS, 3e-4),
        (kapB, 3e-4), (kapC, 6e-4), (kapK, 9e-4),
    )
    M_kap = Halus(n=(0.0, -0.18, 0.98), P=P_all, halus=W_all, atas=(0.0, 1.0, 0.0), genap=True, h=0.14, lam=5.0, tahan=0.003)
    c_dg = jatuh(M_kap, kapDg); c_dl = jatuh(M_kap, kapDl)
    c_s  = jatuh(M_kap, kapS);  c_b  = jatuh(M_kap, kapB); c_c = jatuh(M_kap, kapC)
    c_dg[0, 0] = 0.0; c_b[0, 0] = 0.0; c_c[:, 0] = 0.0
    c_c[0] = c_dg[0]; c_c[-1] = c_b[0]; c_dl[0] = c_dg[-1]; c_s[0] = c_dl[-1]; c_b[-1] = c_s[-1]

    return kulit(
        'Kap_Mesin',
        [dict(k=[c_c[::-1], c_dg, c_dl, c_s, c_b[::-1]], M=M_kap, n=(0.0, -0.18, 0.98), pagar=0.006)],
        'Cat', h=0.016, r=0.0022, celah=0.0015, sisip=0.012, cermin=True, tepi=True,
    )

def _spatbor_depan():
    """Spatbor depan blister BNR34 berbagi tepi tepat dengan Kap_Mesin (`kapS`) & Pintu (`s=0.72..0.86`)."""
    K = G.kurva_kap()
    kapS = K['kapS']  # s dari -0.64 ke +0.65
    # Grid (s, v) dengan potongan lengkung roda depan tepat pada s in [-0.352, +0.352]
    nu, nv = 42, 18
    ss = np.linspace(-0.625, 0.720, nu)
    pts = np.zeros((nu, nv, 3))
    for i, sv in enumerate(ss):
        # Tepi atas: mengikuti kapS tepat hingga s=0.65, lalu lanjut halus ke pangkal pilar A (s=0.72)
        if sv <= kapS[-1, 1]:
            x_top = float(np.interp(sv, kapS[:, 1], kapS[:, 0])) + 0.003
            z_top = float(np.interp(sv, kapS[:, 1], kapS[:, 2]))
        else:
            t_a = (sv - kapS[-1, 1]) / max(0.720 - kapS[-1, 1], 1e-6)
            x_top = kapS[-1, 0] + 0.003 + 0.018 * t_a
            z_top = kapS[-1, 2] - 0.006 * t_a

        # Tepi bawah: di depan roda depan mengikuti garis atas bumper (z=0.545), lalu lengkung roda, lalu side skirt z=0.205
        if sv < 0.0:
            z_bot = max(float(G.arch_z_front(sv)), 0.545)
        elif sv <= G.ARCH_F_R:
            z_bot = max(float(G.arch_z_front(sv)), 0.205)
        else:
            z_bot = 0.205

        vs = np.linspace(0.0, 1.0, nv)
        for j, v in enumerate(vs):
            # v=0 adalah tepi atas (kapS), v=1 adalah tepi bawah (bumper/arch/skirt)
            zv = z_top * (1.0 - v) + z_bot * v
            # Roll bahu atas fender dari tepi kap (x_top) keluar ke bidang sisi blister x_sisi_r34
            x_side = float(G.x_sisi_r34(sv, zv))
            blend = G._sm(v / 0.26)
            xv = x_top * (1.0 - blend) + x_side * blend
            # Tambah sedikit mahkota fender atas (+8 mm) di atas roda depan seperti BNR34 asli
            crown_f = 0.009 * math.sin(math.pi * min(v / 0.45, 1.0)) * G._sm((0.55 - abs(sv)) / 0.25) if v < 0.45 else 0.0
            pts[i, j] = (xv, sv, zv + crown_f)

    ob = _grid_mesh('Spatbor_Depan', pts, 'Cat', cermin=True, flip=False, rim_depth=0.014, rim_in=0.0018)

    # Tambah lampu sein samping oranye & emblem GT kecil di fender depan
    bm = bmesh.new()
    # Side repeater amber (s=0.45..0.52, z=0.635..0.660)
    x_rep = float(G.x_sisi_r34(0.485, 0.648)) + 0.005
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x_rep + v.co.x * 0.010, HALF_WB - (0.485 + v.co.y * 0.056), 0.648 + v.co.z * 0.022))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect='EDGES', clamp_overlap=True)
    jadi('Sein_Samping', bm, 'Sein_Oranye', cermin=True, sudut=35.0)
    return ob

def _pintu():
    """Panel pintu BNR34 (s=0.722..1.934) dengan lipatan karakter bawah (dRB) & gagang pintu cekung."""
    nu, nv = 34, 18
    ss = np.linspace(0.722, 1.934, nu)
    pts = np.zeros((nu, nv, 3))
    for i, sv in enumerate(ss):
        t = (sv - 0.722) / (1.934 - 0.722)
        # Sabuk atas pintu dari dFT (0.761, 0.862, 0.858) ke dRT (0.822, 1.936, 0.926)
        z_top = 0.865 + 0.061 * t
        z_bot = 0.205 + 0.005 * t
        for j, v in enumerate(np.linspace(0.0, 1.0, nv)):
            zv = z_top * (1.0 - v) + z_bot * v
            xv = float(G.x_sisi_r34(sv, zv))
            # Celah tegas 1.5 mm di tepi pintu
            pts[i, j] = (xv, sv, zv)
    ob = _grid_mesh('Pintu', pts, 'Cat', cermin=True, flip=False, rim_depth=0.014, rim_in=0.0018)

    # Gagang pintu BNR34 OEM di hdl = (0.849, 1.766, 0.798)
    bm = bmesh.new()
    s_h, z_h = 1.766, 0.798
    x_h = float(G.x_sisi_r34(s_h, z_h)) + 0.006
    # Bingkai dasar hitam/sewarna
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x_h + v.co.x * 0.014, HALF_WB - (s_h + v.co.y * 0.145), z_h + v.co.z * 0.042))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=2, affect='EDGES', clamp_overlap=True)
    jadi('Gagang_Pintu', bm, 'Cat', cermin=True, sudut=38.0)
    return ob

def _side_skirt():
    """OEM BNR34 Side Skirt sepanjang bawah fender depan, pintu, hingga lengkung roda belakang (s=0.355..2.310)."""
    nu, nv = 32, 10
    ss = np.linspace(0.355, 2.310, nu)
    pts = np.zeros((nu, nv, 3))
    for i, sv in enumerate(ss):
        t = (sv - 0.355) / (2.310 - 0.355)
        z_top = 0.212 + 0.008 * t
        z_bot = 0.138 + 0.012 * t
        x_base = float(G.x_sisi_r34(sv, 0.215))
        # Profil potongan side skirt OEM: keluar 16 mm di bibir atas, tegak, lalu melipat ke kolong
        prof = [
            (x_base - 0.004, z_top),
            (x_base + 0.016, z_top - 0.008),
            (x_base + 0.020, z_top - 0.025),
            (x_base + 0.018, z_bot + 0.016),
            (x_base + 0.012, z_bot + 0.004),
            (x_base - 0.006, z_bot),
            (x_base - 0.045, z_bot + 0.002),
            (x_base - 0.090, z_bot + 0.006),
            (x_base - 0.120, z_bot + 0.012),
            (x_base - 0.140, z_bot + 0.022),
        ]
        # Sedikit spat kecil di ujung belakang dekat roda belakang
        spat = 0.008 * G._sm((sv - 2.15) / 0.14)
        for j, (px, pz) in enumerate(prof):
            pts[i, j] = (px + (spat if j < 5 else 0.0), sv, pz)
    return _grid_mesh('Side_Skirt', pts, 'Cat', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

def _bodi_belakang():
    """Panel quarter belakang blister BNR34 (s=1.936..3.46) dengan lengkung roda belakang eksak & bahu tajam."""
    nu, nv = 46, 20
    ss = np.linspace(1.936, 3.455, nu)
    pts = np.zeros((nu, nv, 3))
    for i, sv in enumerate(ss):
        # Tepi atas: mengikuti sabuk kuarter (s=1.936..2.38), lalu garis bahu atas mulus ke trC (s=3.455)
        if sv <= 2.381:
            t_q = (sv - 1.936) / (2.381 - 1.936)
            z_top = 0.926 + (0.956 - 0.926) * t_q
            x_top = 0.822 + (0.768 - 0.822) * t_q
        else:
            t_d = (sv - 2.381) / (3.455 - 2.381)
            z_top = 0.956 + 0.014 * math.sin(math.pi * t_d) - 0.036 * (t_d ** 1.6)
            x_top = 0.768 - 0.060 * (t_d ** 1.3)

        # Tepi bawah: rocker (s<2.31), lengkung roda belakang, lalu garis atas bumper belakang z=0.616 (tanpa tonjolan sisa)
        if sv < WB - G.ARCH_R_R:
            z_bot = 0.212
        elif sv <= WB:
            z_bot = max(float(G.arch_z_rear(sv)), 0.212)
        else:
            z_bot = max(float(G.arch_z_rear(sv)), 0.616)

        for j, v in enumerate(np.linspace(0.0, 1.0, nv)):
            zv = z_top * (1.0 - v) + z_bot * v
            x_side = float(G.x_sisi_r34(sv, zv))
            # Di belakang jendela (s>2.38), dek bahu datar dari x_top keluar ke tepi bahu samping lalu turun tegak
            if sv > 2.381:
                blend = G._sm(v / 0.22)
            else:
                blend = G._sm(v / 0.15)
            xv = x_top * (1.0 - blend) + x_side * blend
            # Lengkungan sudut belakang menyapu ke s_muka_belakang di ujung s > 3.35
            s_cur = sv
            if sv > 3.32:
                s_back = float(G.s_muka_belakang(xv, zv))
                w_b = G._sm((sv - 3.32) / (3.455 - 3.32))
                s_cur = sv * (1.0 - w_b) + min(sv, s_back) * w_b
            pts[i, j] = (xv, s_cur, zv)

    ob = _grid_mesh('Bodi_Belakang', pts, 'Cat', cermin=True, flip=False, rim_depth=0.014, rim_in=0.0018)

    # Tutup tangki bensin melengkung mengikuti kontur blister sisi KANAN saja (s=2.62..2.83, z=0.700..0.822)
    pts_fuel = np.zeros((8, 8, 3))
    for i, sv in enumerate(np.linspace(2.62, 2.83, 8)):
        for j, zv in enumerate(np.linspace(0.822, 0.700, 8)):
            pts_fuel[i, j] = (float(G.x_sisi_r34(sv, zv)) + 0.0022, sv, zv)
    _grid_mesh('Tutup_Bensin', pts_fuel, 'Cat', cermin=False, flip=False, rim_depth=0.004, rim_in=0.001)
    return ob

def _atap_dan_pilar():
    """Atap BNR34 + rel tetes hitam + Pilar A & C sewarna bodi + Pilar B hitam + Backing gelap anti-tembus."""
    GH = G.kurva_greenhouse()
    atapD, atapS, atapC, atapB = GH['atapD'], GH['atapS'], GH['atapC'], GH['atapB']
    pilarA, pilarC = GH['pilarA'], GH['pilarC']

    # 1. Panel Atap utama (Class-A simetris)
    P_all, W_all = gab((atapD, 3e-4), (atapS, 3e-4), (atapB, 3e-4), (atapC, 4e-4))
    M_atap = Halus(n=(0.0, 0.0, 1.0), P=P_all, halus=W_all, atas=(0.0, 1.0, 0.0), genap=True, h=0.12, lam=3.0)
    c_d = jatuh(M_atap, atapD); c_s = jatuh(M_atap, atapS); c_b = jatuh(M_atap, atapB); c_c = jatuh(M_atap, atapC)
    c_d[0, 0] = 0.0; c_b[0, 0] = 0.0; c_c[:, 0] = 0.0
    c_c[0] = c_d[0]; c_c[-1] = c_b[0]; c_s[0] = c_d[-1]; c_b[-1] = c_s[-1]

    ob_atap = kulit(
        'Atap',
        [dict(k=[c_c[::-1], c_d, c_s, c_b[::-1]], M=M_atap, n=(0.0, 0.0, 1.0), pagar=0.005)],
        'Cat', h=0.018, r=0.0020, celah=0.0012, sisip=0.010, cermin=True, tepi=True,
    )

    # 2. Rel lis atap hitam (roof drip molding dari pangkal Pilar A ke pangkal Pilar C)
    bm_rel = bmesh.new()
    rail_pts = np.vstack([pilarA, atapS[1:], pilarC[1:]])
    for i in range(len(rail_pts) - 1):
        p0, p1 = rail_pts[i], rail_pts[i + 1]
        for off_x, off_z in ((-0.004, 0.003), (0.012, 0.003), (0.012, -0.006), (-0.004, -0.006)):
            pass
    # Build continuous clean strip along rail_pts
    rings = []
    for p in rail_pts:
        x, s, z = p
        r = [
            bm_rel.verts.new(B(x - 0.005, s, z + 0.003)),
            bm_rel.verts.new(B(x + 0.014, s, z + 0.001)),
            bm_rel.verts.new(B(x + 0.014, s, z - 0.009)),
            bm_rel.verts.new(B(x - 0.005, s, z - 0.009)),
        ]
        rings.append(r)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_rel.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm_rel, faces=bm_rel.faces)
    jadi('Lis_Atap', bm_rel, 'Karet_Hitam', cermin=True, sudut=40.0)

    # 3. Pilar A + Rel Atas Samping + Pilar C (satu bingkai struktur sewarna bodi tanpa celah!)
    # Pilar A (s=0.68..1.30): tabung segiempat terpahat dari pilarA luar ke bingkai kaca samping
    nu_a, nv_a = 20, 8
    pts_a = np.zeros((nu_a, nv_a, 3))
    for i in range(nu_a):
        t = i / (nu_a - 1)
        x0, s0, z0 = pilarA[i]
        # Tebal pilar A ~52 mm di bawah, ~44 mm di atas
        w_p = 0.052 - 0.008 * t
        prof = [
            (x0 - 0.010, s0 + 0.006, z0 - 0.008),
            (x0 + 0.002, s0 + 0.002, z0 + 0.002),
            (x0 + 0.018, s0 + 0.018, z0 - 0.002),
            (x0 + 0.032, s0 + w_p * 0.75, z0 - 0.014),
            (x0 + 0.036, s0 + w_p, z0 - 0.028),
            (x0 + 0.015, s0 + w_p * 0.85, z0 - 0.036),
            (x0 - 0.010, s0 + w_p * 0.50, z0 - 0.036),
            (x0 - 0.018, s0 + 0.012, z0 - 0.022),
        ]
        for j, p in enumerate(prof):
            pts_a[i, j] = p
    _grid_mesh('Pilar_A', pts_a, 'Cat', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

    # Rel atap samping (cant rail antara Pilar A & Pilar C, s=1.29..2.32)
    nu_r, nv_r = 24, 6
    pts_r = np.zeros((nu_r, nv_r, 3))
    for i in range(nu_r):
        x0, s0, z0 = atapS[i]
        prof = [
            (x0 - 0.005, s0, z0 + 0.001),
            (x0 + 0.016, s0, z0 - 0.003),
            (x0 + 0.034, s0, z0 - 0.014),
            (x0 + 0.044, s0, z0 - 0.032),
            (x0 + 0.015, s0, z0 - 0.042),
            (x0 - 0.015, s0, z0 - 0.036),
        ]
        for j, p in enumerate(prof):
            pts_r[i, j] = p
    _grid_mesh('Rel_Atap_Samping', pts_r, 'Cat', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

    # Pilar C lebar khas Skyline R34 (menyambung mulus antara kaca belakang pilarC & kaca kuarter qwR!)
    nu_c, nv_c = 20, 10
    pts_c = np.zeros((nu_c, nv_c, 3))
    qw_back = np.array([
        [0.575, 2.150, 1.215],
        [0.625, 2.275, 1.150],
        [0.688, 2.365, 1.050],
        [0.754, 2.385, 0.956],
    ])
    qw_back_i = G.interp_curve(qw_back, nu_c)
    for i in range(nu_c):
        p_rear = pilarC[i]
        p_front = qw_back_i[i]
        for j, v in enumerate(np.linspace(0.0, 1.0, nv_c)):
            # Kurva melengkung keluar halus dari tepi kaca belakang ke tepi kaca kuarter
            p = p_rear * (1.0 - v) + p_front * v
            bulge = 0.018 * math.sin(math.pi * v)
            pts_c[i, j] = (p[0] + bulge, p[1], p[2] + 0.005 * math.sin(math.pi * v))
    _grid_mesh('Pilar_C', pts_c, 'Cat', cermin=True, flip=True, rim_depth=0.014, rim_in=0.0015)

    # Pilar B satin hitam (s=1.89..1.98, menghubungkan sabuk dRT ke rel atap!)
    bm_b = bmesh.new()
    s_b0, s_b1 = 1.885, 1.975
    n_b = 10
    rings_b = []
    for k in range(n_b):
        t = k / (n_b - 1)
        zv = 0.915 + (1.242 - 0.915) * t
        xv = 0.805 * (1.0 - t) + 0.578 * t + 0.018 * math.sin(math.pi * t)
        rings_b.append([
            bm_b.verts.new(B(xv, s_b0, zv)),
            bm_b.verts.new(B(xv, s_b1, zv)),
            bm_b.verts.new(B(xv - 0.025, s_b1, zv)),
            bm_b.verts.new(B(xv - 0.025, s_b0, zv)),
        ])
    for i in range(n_b - 1):
        r0, r1 = rings_b[i], rings_b[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_b.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    jadi('Pilar_B', bm_b, 'Karet_Hitam', cermin=True, sudut=35.0)
    return ob_atap

def _bagasi_dan_panel_belakang():
    """Dek bagasi atas (s=2.87..3.48) + tutup bagasi belakang tegak + panel lampu bulat + garnish SKYLINE."""
    GH = G.kurva_greenhouse()
    rw_bot = GH['rw_bot']

    # 1. Dek atas bagasi (s=2.875..3.475, x=0..0.70)
    nu, nv = 16, 22
    pts_deck = np.zeros((nu, nv, 3))
    xs = np.linspace(0.0, 0.698, nv)
    for j, xv in enumerate(xs):
        t_x = xv / 0.698
        s_front = float(np.interp(xv, rw_bot[:, 0], rw_bot[:, 1]))
        z_front = float(np.interp(xv, rw_bot[:, 0], rw_bot[:, 2]))
        # Ujung belakang bagasi (bagasiB): melengkung rapi dari (0, 3.485, 0.952) ke trC (0.70, 3.345, 0.922)
        s_rear = 3.485 - 0.025 * (t_x ** 2) - 0.115 * (t_x ** 4.2)
        z_rear = 0.952 - 0.030 * (t_x ** 2.2)
        for i, u in enumerate(np.linspace(0.0, 1.0, nu)):
            sv = s_front * (1.0 - u) + s_rear * u
            zv = z_front * (1.0 - u) + z_rear * u + 0.008 * math.sin(math.pi * u)
            pts_deck[i, j] = (xv, sv, zv)
    _grid_mesh('Bagasi_Atas', pts_deck, 'Cat', cermin=True, flip=True, rim_depth=0.012, rim_in=0.0018, rim_edges=(True, True, False, True))

    # 2. Panel vertikal bagasi tengah (x=0..0.346, z=0.682..0.952 — antar garis celah trB!)
    nu_t, nv_t = 14, 16
    pts_tr = np.zeros((nu_t, nv_t, 3))
    for i, zv in enumerate(np.linspace(0.950, 0.682, nu_t)):
        for j, xv in enumerate(np.linspace(0.0, 0.345, nv_t)):
            t_x = xv / 0.698
            z_top_x = 0.952 - 0.030 * (t_x ** 2.2)
            zc = min(zv, z_top_x)
            sv = float(G.s_muka_belakang(xv, zc))
            pts_tr[i, j] = (xv, sv, zc)
    _grid_mesh('Bagasi_Belakang', pts_tr, 'Cat', cermin=True, flip=False, rim_depth=0.010, rim_in=0.0016, rim_edges=(True, True, False, True))

    # 3. Panel lampu belakang vertikal (x=0.348..0.775, z=0.620..0.935 — tempat 4 lampu bulat ikonik!)
    nu_p, nv_p = 16, 20
    pts_pl = np.zeros((nu_p, nv_p, 3))
    for j, xv in enumerate(np.linspace(0.348, 0.775, nv_p)):
        t_x = min(xv / 0.698, 1.0)
        z_top_x = 0.952 - 0.030 * (t_x ** 2.2) - 0.015 * max(0.0, (xv - 0.698) / 0.08)
        for i, v in enumerate(np.linspace(0.0, 1.0, nu_p)):
            zv = z_top_x * (1.0 - v) + 0.620 * v
            sv = float(G.s_muka_belakang(xv, zv))
            pts_pl[i, j] = (xv, sv, zv)
    _grid_mesh('Panel_Lampu_Belakang', pts_pl, 'Cat', cermin=True, flip=False, rim_depth=0.010, rim_in=0.0014)

    # 4. Panel ceruk SKYLINE di bawah tutup bagasi (x=0..0.348, z=0.620..0.682)
    nu_s, nv_s = 6, 14
    pts_sk = np.zeros((nu_s, nv_s, 3))
    for i, zv in enumerate(np.linspace(0.682, 0.620, nu_s)):
        for j, xv in enumerate(np.linspace(0.0, 0.352, nv_s)):
            sv = float(G.s_muka_belakang(xv, zv))
            pts_sk[i, j] = (xv, sv, zv)
    _grid_mesh('Panel_Skyline_Bawah', pts_sk, 'Cat', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

def bangun():
    _kap_mesin()
    _spatbor_depan()
    _pintu()
    _side_skirt()
    _bodi_belakang()
    _atap_dan_pilar()
    _bagasi_dan_panel_belakang()
